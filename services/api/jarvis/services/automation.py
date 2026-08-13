"""Application control, files, browser, search."""

import logging
import os
import re
import shutil
import subprocess
import sys
import webbrowser
import asyncio
from pathlib import Path
from urllib.parse import quote_plus

from jarvis.core.config import get_settings
from jarvis.core.exceptions import OfflineError, ValidationError

logger = logging.getLogger("jarvis.services.automation")

# Windows-friendly app names for `start <name>`
_WIN_APPS: dict[str, str] = {
    "chrome": "chrome",
    "firefox": "firefox",
    "edge": "msedge",
    "notepad": "notepad",
    "calculator": "calc",
    "word": "winword",
    "excel": "excel",
    "vlc": "vlc",
    "spotify": "spotify",
    "vscode": "code",
    "vs code": "code",
    "terminal": "wt",
    "cmd": "cmd",
    "powershell": "powershell",
    "paint": "mspaint",
    "photos": "photos",
}


def _safe_name(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._ -]+", "", value).strip(" ._-")
    cleaned = re.sub(r"\s+", "-", cleaned)
    return cleaned or fallback


def _unique_dir(path: Path) -> Path:
    if not path.exists():
        return path
    for index in range(2, 100):
        candidate = path.with_name(f"{path.name}-{index}")
        if not candidate.exists():
            return candidate
    raise ValidationError(f"Could not find a free project folder near: {path}")


def _parse_project_files(text: str) -> dict[str, str] | None:
    """Robust parsing of code files from LLM responses using multiple format strategies."""
    import json
    cleaned_text = text.strip()
    if cleaned_text.startswith("```"):
        lines = cleaned_text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned_text = "\n".join(lines).strip()

    # --- METHOD 1: Standard JSON ---
    try:
        parsed = json.loads(cleaned_text)
        if isinstance(parsed, dict):
            if "files" in parsed and isinstance(parsed["files"], dict):
                return parsed["files"]
            elif all(isinstance(k, str) and isinstance(v, str) for k, v in parsed.items()):
                return parsed
    except Exception:
        pass

    # --- METHOD 2: Custom Separator Tags (XML, brackets, or dashes) ---
    files = {}
    start_pattern = re.compile(
        r'(?:^|\n)(?:\[FILE:\s*([a-zA-Z0-9_\-\.\/\\ ]+)\]|---\s*FILE:\s*([a-zA-Z0-9_\-\.\/\\ ]+)\s*---|===\s*FILE:\s*([a-zA-Z0-9_\-\.\/\\ ]+)\s*===|<file\s+name="([a-zA-Z0-9_\-\.\/\\ ]+)">)',
        re.IGNORECASE
    )
    
    matches = list(start_pattern.finditer(cleaned_text))
    if matches:
        for i, match in enumerate(matches):
            filename = match.group(1) or match.group(2) or match.group(3) or match.group(4)
            filename = filename.strip()
            
            start_idx = match.end()
            end_idx = matches[i+1].start() if i + 1 < len(matches) else len(cleaned_text)
            
            content = cleaned_text[start_idx:end_idx]
            content = re.split(r'\[/FILE\]|</file>|---\s*(?:END|FILE_END|END_FILE|END\s+FILE|END\s+OF\s+FILE)\s*---|===\s*(?:END|FILE_END|END_FILE|END\s+FILE|END\s+OF\s+FILE)\s*===', content, flags=re.IGNORECASE)[0].strip()
            files[filename] = content
            
        if files:
            return files

    # --- METHOD 3: Markdown Blocks with Headers ---
    block_pattern = re.compile(
        r'(?:^|\n)(?:(?:#+|\*+)\s*`?([a-zA-Z0-9_\-\.\/\\ ]+)`?|File:\s*`?([a-zA-Z0-9_\-\.\/\\ ]+)`?)\s*\n\s*```[a-zA-Z0-9_-]*\n(.*?)\n```',
        re.DOTALL | re.IGNORECASE
    )
    for match in block_pattern.finditer(cleaned_text):
        filename = match.group(1) or match.group(2)
        filename = filename.strip()
        content = match.group(3)
        files[filename] = content

    if files:
        return files

    # --- METHOD 4: Loose JSON Regex Parsing ---
    loose_files = {}
    json_body = cleaned_text
    matches_loose = re.finditer(r'"([^"]+)":\s*"((?:[^"\\]|\\.)*)"', json_body)
    for m in matches_loose:
        key = m.group(1)
        val = m.group(2)
        if key == "files":
            continue
        try:
            val_decoded = json.loads(f'"{val}"')
            loose_files[key] = val_decoded
        except Exception:
            val_decoded = val.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\')
            loose_files[key] = val_decoded
            
    # Handle last possibly truncated pair
    last_key_match = list(re.finditer(r'"([^"]+)":\s*"', json_body))
    if last_key_match:
        last_m = last_key_match[-1]
        key = last_m.group(1)
        if key != "files" and key not in loose_files:
            val_truncated = json_body[last_m.end():].strip()
            val_truncated = re.sub(r'[\s\}\]]*$', '', val_truncated)
            val_decoded = val_truncated.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\')
            loose_files[key] = val_decoded

    if loose_files:
        return loose_files

    # --- METHOD 5: Handling raw truncated HTML/CSS if only one file was written/expected ---
    if "<html" in cleaned_text.lower() or "<!doctype" in cleaned_text.lower():
        return {"index.html": text}

    return None


def _verify_project_files(files: dict[str, str]) -> tuple[bool, str]:
    """Verify syntactic correctness of Python files and standard layout of HTML files."""
    import py_compile
    import tempfile
    from pathlib import Path

    if not files:
        return False, "No files generated."

    for rel_path, content in files.items():
        rel_path_lower = rel_path.lower()
        if rel_path_lower.endswith(".py"):
            try:
                with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as temp_file:
                    temp_file.write(content)
                    temp_path = temp_file.name
                try:
                    py_compile.compile(temp_path, doraise=True)
                except py_compile.PyCompileError as e:
                    return False, f"Python Syntax Error in {rel_path}: {e.msg}"
                finally:
                    try:
                        Path(temp_path).unlink()
                    except Exception:
                        pass
            except Exception as e:
                # Skip verification if tempfile creation fails
                pass
        elif rel_path_lower.endswith((".html", ".htm")):
            if "<html" not in content.lower() and "<!doctype" not in content.lower():
                return False, f"HTML file {rel_path} lacks standard <html> or <!DOCTYPE html> structure."
    return True, "Success"


class AutomationService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _find_windows_app(self, name: str) -> Path | None:
        """Scan desktop and start menu for matching shortcut or application."""
        import os
        from pathlib import Path

        search_dirs = []

        # 1. User Desktop
        desktop = Path.home() / "Desktop"
        if desktop.exists():
            search_dirs.append(desktop)

        # 2. Public Desktop
        public_desktop = Path("C:/Users/Public/Desktop")
        if public_desktop.exists():
            search_dirs.append(public_desktop)

        # 3. User Start Menu Programs
        appdata = os.environ.get("APPDATA")
        if appdata:
            user_start = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            if user_start.exists():
                search_dirs.append(user_start)

        # 4. System Start Menu Programs
        sys_start = Path("C:/ProgramData/Microsoft/Windows/Start Menu/Programs")
        if sys_start.exists():
            search_dirs.append(sys_start)

        name_lower = name.lower().strip()
        candidates = []

        for d in search_dirs:
            try:
                for p in d.rglob("*"):
                    if p.is_file() and p.suffix.lower() in (".lnk", ".exe"):
                        stem_lower = p.stem.lower()
                        if stem_lower == name_lower:
                            return p  # Exact match
                        if name_lower in stem_lower:
                            candidates.append(p)
            except Exception as e:
                logger.warning("Error scanning directory %s: %s", d, e)

        if candidates:
            # Return shortest name match first to optimize matching accuracy (e.g. Chrome vs Chrome Canary)
            candidates.sort(key=lambda x: len(x.stem))
            return candidates[0]

        return None

    async def launch_application(self, name_or_path: str) -> bool:
        name = name_or_path.strip()
        key = name.lower()

        if sys.platform == "win32":
            app = _WIN_APPS.get(key, name)
            
            # Try to find app dynamically via shortcut/desktop scanning
            shortcut = self._find_windows_app(app)
            if shortcut:
                try:
                    os.startfile(str(shortcut))  # noqa: S606
                    logger.info("Launched app via shortcut: %s", shortcut)
                    return True
                except Exception as e:
                    logger.warning("Shortcut launch failed for %s: %s", shortcut, e)

            # Fallback to standard start command
            try:
                subprocess.Popen(  # noqa: S603
                    ["cmd", "/c", "start", "", app],
                    shell=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True
            except Exception as e:
                logger.warning("Windows launch failed for %s: %s", app, e)

        try:
            if sys.platform == "win32" and Path(name).exists():
                os.startfile(name)  # noqa: S606
            elif sys.platform == "win32":
                subprocess.Popen(f'start "" "{name}"', shell=True)  # noqa: S602,S603
            else:
                subprocess.Popen([name], shell=False)  # noqa: S603
            return True
        except Exception as e:
            logger.warning("Launch failed: %s", e)
            return False

    async def open_url(self, url: str) -> None:
        if self.settings.offline_mode and url.startswith("http"):
            raise OfflineError("Browser blocked in offline mode")
        webbrowser.open(url)

    def open_path(self, path: str) -> str:
        p = Path(path).expanduser().resolve()
        if not p.exists():
            raise ValidationError(f"Path does not exist: {path}")
        if sys.platform == "win32":
            os.startfile(str(p))  # noqa: S606
        else:
            subprocess.Popen(["xdg-open", str(p)], shell=False)  # noqa: S603
        return str(p)

    async def browser_navigate(self, url: str, max_chars: int = 10000) -> str:
        if not self.settings.enable_browser_automation:
            raise ValidationError("Browser automation disabled")
        if self.settings.offline_mode:
            raise OfflineError("Browser automation unavailable offline")

        from playwright.async_api import async_playwright

        profile_dir = Path.home() / "AppData" / "Roaming" / "Jarvis" / "browser_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)

        async with async_playwright() as p:
            # Launch persistent context to keep cookies/session state
            context = await p.chromium.launch_persistent_context(
                str(profile_dir),
                headless=True,
                args=["--disable-dev-shm-usage", "--no-sandbox"]
            )
            try:
                page = await context.new_page()
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                title = await page.title()
                text = await page.inner_text("body")
                
                # Clean up text lines
                lines = [line.strip() for line in text.splitlines()]
                cleaned_lines = []
                last_empty = False
                for line in lines:
                    if line:
                        cleaned_lines.append(line)
                        last_empty = False
                    elif not last_empty:
                        cleaned_lines.append("")
                        last_empty = True
                
                cleaned_text = "\n".join(cleaned_lines).strip()
                return f"{title}\n{cleaned_text[:max_chars]}"
            finally:
                await context.close()

    async def web_search(self, query: str, max_results: int = 5) -> list[dict]:
        if not self.settings.enable_web_search:
            raise ValidationError("Web search disabled")
        if self.settings.offline_mode:
            raise OfflineError("Web search unavailable offline")

        from ddgs import DDGS

        results = []
        try:
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append(
                        {
                            "title": r.get("title"),
                            "url": r.get("href"),
                            "snippet": r.get("body"),
                        }
                    )
        except Exception as e:
            logger.warning("Default DuckDuckGo text search failed: %s", e)

        if not results:
            logger.info("Retrying DuckDuckGo text search with backend='bing'")
            try:
                with DDGS() as ddgs:
                    for r in ddgs.text(query, backend="bing", max_results=max_results):
                        results.append(
                            {
                                "title": r.get("title"),
                                "url": r.get("href"),
                                "snippet": r.get("body"),
                            }
                        )
            except Exception as e:
                logger.error("DuckDuckGo bing backend search failed: %s", e)

        return results

    async def search_in_edge(self, query: str, max_results: int = 5) -> dict:
        clean_query = query.strip()
        if not clean_query:
            raise ValidationError("Search query is empty")
        if self.settings.offline_mode:
            raise OfflineError("Web search unavailable offline")

        search_url = f"https://www.bing.com/search?q={quote_plus(clean_query)}"
        if sys.platform == "win32":
            subprocess.Popen(  # noqa: S603
                ["cmd", "/c", "start", "", "msedge", search_url],
                shell=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            webbrowser.open(search_url)

        results = await self.web_search(clean_query, max_results=max_results)
        if not results:
            results = await self._bing_search_results(search_url, max_results=max_results)
        return {
            "query": clean_query,
            "url": search_url,
            "results": results,
        }

    async def search_in_chrome(self, query: str, max_results: int = 5) -> dict:
        clean_query = query.strip()
        if not clean_query:
            raise ValidationError("Search query is empty")
        if self.settings.offline_mode:
            raise OfflineError("Web search unavailable offline")

        search_url = f"https://www.google.com/search?q={quote_plus(clean_query)}"
        chrome_launched = False

        if sys.platform == "win32":
            chrome_path = self._find_windows_app("chrome") or self._find_windows_app("google chrome")
            if chrome_path:
                try:
                    subprocess.Popen(  # noqa: S603
                        ["cmd", "/c", "start", "", str(chrome_path), search_url],
                        shell=False,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    chrome_launched = True
                except Exception as e:
                    logger.warning("Failed to launch Chrome via shortcut for search: %s", e)
            
            if not chrome_launched:
                try:
                    subprocess.Popen(  # noqa: S603
                        ["cmd", "/c", "start", "", "chrome", search_url],
                        shell=False,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    chrome_launched = True
                except Exception as e:
                    logger.warning("Failed to launch Chrome via start command: %s", e)

        if not chrome_launched:
            webbrowser.open(search_url)

        results = await self.web_search(clean_query, max_results=max_results)
        if not results:
            fallback_url = f"https://www.bing.com/search?q={quote_plus(clean_query)}"
            results = await self._bing_search_results(fallback_url, max_results=max_results)
        return {
            "query": clean_query,
            "url": search_url,
            "results": results,
        }

    async def _bing_search_results(self, search_url: str, max_results: int = 5) -> list[dict]:
        from xml.etree import ElementTree

        import httpx

        rss_url = search_url.replace("/search?", "/search?format=rss&", 1)
        try:
            async with httpx.AsyncClient(
                timeout=15,
                follow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0"},
            ) as client:
                response = await client.get(rss_url)
                response.raise_for_status()
        except Exception as e:
            logger.warning("Bing search fallback failed: %s", e)
            return []

        try:
            root = ElementTree.fromstring(response.text)
        except ElementTree.ParseError as e:
            logger.warning("Bing RSS parse failed: %s", e)
            return []

        results: list[dict] = []
        for item in root.findall("./channel/item")[:max_results]:
            title = item.findtext("title") or "Untitled"
            url = item.findtext("link") or ""
            snippet = item.findtext("description") or ""
            results.append({"title": title.strip(), "url": url.strip(), "snippet": snippet.strip()})
        return results

    def list_directory(self, path: str) -> list[dict]:
        p = Path(path).expanduser().resolve()
        if not p.is_dir():
            raise ValidationError(f"Not a directory: {path}")
        return [
            {"name": x.name, "is_dir": x.is_dir(), "size": x.stat().st_size if x.is_file() else None}
            for x in sorted(p.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
        ]

    def list_top_files(self, path: str, limit: int = 5) -> list[dict]:
        p = Path(path).expanduser().resolve()
        if not p.is_dir():
            raise ValidationError(f"Not a directory: {path}")

        files: list[dict] = []
        for entry in p.iterdir():
            try:
                if entry.is_file():
                    stat = entry.stat()
                    files.append(
                        {
                            "name": entry.name,
                            "path": str(entry),
                            "size": stat.st_size,
                            "modified_at": stat.st_mtime,
                        }
                    )
            except (OSError, PermissionError):
                continue

        files.sort(key=lambda item: item["size"], reverse=True)
        return files[:limit]

    def read_file(self, path: str) -> str:
        p = Path(path).expanduser().resolve()
        if not p.is_file():
            raise ValidationError(f"Not a file: {path}")
        size = p.stat().st_size
        if size > self.settings.max_file_read_bytes:
            raise ValidationError(f"File too large: {size} bytes")
        return p.read_text(encoding="utf-8", errors="replace")

    def write_file(self, path: str, content: str) -> None:
        p = Path(path).expanduser().resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    # ── NEW FILE/FOLDER TOOLS ──────────────────────────────────────────────────

    def create_folder(self, path: str) -> str:
        """Create a folder (and any missing parents). Returns the resolved path."""
        p = Path(path).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        logger.info("Created folder: %s", p)
        return str(p)

    def create_file(self, path: str, content: str = "") -> str:
        """Create a file with optional content. Creates parent dirs. Returns resolved path."""
        p = Path(path).expanduser().resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        logger.info("Created file: %s", p)
        return str(p)

    async def create_project(self, kind: str, location: str, name: str, description: str = "") -> dict:
        """Create a small verified project from built-in templates or dynamically using AI."""
        import json
        from jarvis.services.llm import LLMService

        base = Path(location).expanduser().resolve()
        base.mkdir(parents=True, exist_ok=True)

        project_name = _safe_name(name, self._default_project_name(kind))

        # Fetch design system recommendations for visual projects
        design_system_instructions = ""
        if kind in ("website", "task_manager", "chatbot") or "web" in (description or "").lower():
            python_exe = sys.executable
            script_path = Path("D:/jarvis/.agent/skills/ui-ux-pro-max/scripts/search.py")
            if script_path.exists():
                try:
                    logger.info("Running local ui-ux-pro-max search for project %s: %s", kind, description or name)
                    proc = await asyncio.create_subprocess_exec(
                        python_exe,
                        str(script_path),
                        description or name,
                        "--design-system",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    stdout, stderr = await proc.communicate()
                    if proc.returncode == 0:
                        ds_output = stdout.decode("utf-8", errors="ignore")
                        design_system_instructions = f"\nFor UI design, follow this premium design system recommendation:\n\n{ds_output}\n"
                    else:
                        logger.warning("ui-ux-pro-max search exited with error: %s", stderr.decode("utf-8", errors="ignore"))
                except Exception as e:
                    logger.warning("Failed to run local ui-ux-pro-max search for project: %s", e)

        # Try dynamic generation first
        files = None
        used_dynamic = False
        try:
            llm = LLMService()
            prompt = f"""You are JARVIS, an expert software engineer and UI designer.
Create a complete, fully functional, and highly aesthetic "{kind}" project named "{name}".
Project Description/Requirements: {description or 'Create a generic visually appealing project'}

Requirements:
1. Ensure the UI/UX design is visually stunning, premium, and modern. Use dark or vibrant themes, cohesive color palettes (e.g. teal/cyan, dark slate, soft amber), modern Google Fonts typography (Inter, Outfit, Space Grotesk), smooth animations, glassmorphism, responsive grid layouts, and clean interactive elements.
2. The code MUST be production-ready and fully implemented. Do not use code placeholders or "TODO" comments.
3. Write complete, functional code for each file (e.g. index.html, styles.css, script.js, or main.py).
{design_system_instructions}
Output format:
You MUST output all files of the project. For maximum reliability, output the files using standard custom separator tags, without any commentary or explanations before or after.
For each file, use the following format:

--- FILE: path/to/filename.ext ---
[Full content of the file]
--- END FILE ---

Do NOT wrap the entire response or individual file blocks in generic markdown code blocks (like ```json or ```html) unless you are formatting standard text files. Avoid adding any introductory, concluding, or conversational text.
"""
            response_text = await llm.chat(
                [{"role": "user", "content": prompt}],
                timeout=600.0,
                num_predict=8192,
            )
            
            parsed_files = _parse_project_files(response_text)
            if parsed_files:
                ok, err = _verify_project_files(parsed_files)
                if not ok:
                    logger.warning("Project validation failed: %s. Retrying self-correction...", err)
                    correction_prompt = f"""The previous project code you generated had validation errors:
{err}

Please rewrite the project files to fix this issue.
Output ONLY the complete files using the separator tags format. Do not explain the fix.
"""
                    try:
                        correction_messages = [
                            {"role": "user", "content": prompt},
                            {"role": "assistant", "content": response_text},
                            {"role": "user", "content": correction_prompt}
                        ]
                        corrected_response = await llm.chat(
                            correction_messages,
                            timeout=600.0,
                            num_predict=8192
                        )
                        corrected_files = _parse_project_files(corrected_response)
                        if corrected_files:
                            ok2, err2 = _verify_project_files(corrected_files)
                            if ok2:
                                parsed_files = corrected_files
                                logger.info("Self-healing verification succeeded.")
                            else:
                                logger.warning("Self-corrected project also failed validation: %s. Using first generated files.", err2)
                        else:
                            logger.warning("Failed to parse self-corrected project files.")
                    except Exception as correction_err:
                        logger.warning("Self-correction LLM call failed: %s", correction_err)

                files = parsed_files
                used_dynamic = True
                logger.info("Successfully generated project dynamically using LLM")
            else:
                safe_preview = response_text[:1500].encode('ascii', errors='replace').decode('ascii')
                logger.warning("Parsed object did not contain valid project files. Raw response preview: %r", safe_preview)
        except Exception as e:
            safe_text = locals().get("response_text", "Not generated")
            safe_preview = safe_text[:1500].encode('ascii', errors='replace').decode('ascii')
            logger.warning("Dynamic project generation failed, falling back to templates: %s. Raw response preview: %r", e, safe_preview)

        # Fallback to templates if needed
        if not files:
            files = self._project_files(kind, project_name, description)

        # Determine unique directory name right before creation to avoid race conditions during long LLM calls
        project_dir = _unique_dir(base / project_name)

        written: list[dict] = []
        project_dir.mkdir(parents=True, exist_ok=False)
        for relative_path, content in files.items():
            # Clean up potential LLM tagging errors
            if relative_path.endswith(".css"):
                content = re.sub(r"</?style[^>]*>", "", content, flags=re.IGNORECASE)
            elif relative_path.endswith(".js"):
                content = re.sub(r"</?script[^>]*>", "", content, flags=re.IGNORECASE)

            target = project_dir / relative_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            if not target.is_file():
                raise ValidationError(f"Failed to create file: {target}")
            written.append(
                {
                    "path": str(target),
                    "size": target.stat().st_size,
                }
            )

        logger.info("Created %s project: %s", kind, project_dir)
        return {
            "kind": kind,
            "name": project_name,
            "path": str(project_dir),
            "files": written,
            "used_dynamic": used_dynamic,
        }

    def _default_project_name(self, kind: str) -> str:
        defaults = {
            "task_manager": "jarvis-task-manager",
            "chatbot": "jarvis-chatbot",
            "python_calculator": "jarvis-python-calculator",
            "cpp_calculator": "jarvis-cpp-calculator",
            "java_calculator": "jarvis-java-calculator",
            "python_script": "jarvis-python-script",
            "website": "jarvis-website",
        }
        return defaults.get(kind, "jarvis-project")

    def _project_files(self, kind: str, name: str, description: str) -> dict[str, str]:
        if kind == "task_manager":
            return self._task_manager_files(name)
        if kind == "chatbot":
            return self._chatbot_files(name)
        if kind == "python_calculator":
            return {
                "main.py": _PYTHON_CALCULATOR,
                "README.md": f"# {name}\n\nRun with:\n\n```powershell\npython main.py\n```\n",
            }
        if kind == "cpp_calculator":
            return {
                "main.cpp": _CPP_CALCULATOR,
                "README.md": f"# {name}\n\nCompile and run with:\n\n```bash\ng++ main.cpp -o calculator\n./calculator\n```\n",
            }
        if kind == "java_calculator":
            return {
                "Calculator.java": _JAVA_CALCULATOR,
                "README.md": f"# {name}\n\nCompile and run with:\n\n```bash\njavac Calculator.java\njava Calculator\n```\n",
            }
        if kind == "python_script":
            return {
                "main.py": _PYTHON_SCRIPT.format(description=description or "Generated by JARVIS"),
                "README.md": f"# {name}\n\nRun with:\n\n```powershell\npython main.py\n```\n",
            }
        return self._website_files(name, description)

    def _website_files(self, name: str, description: str) -> dict[str, str]:
        if "portfolio" in description.lower() or "portfolio" in name.lower():
            return {
                "index.html": _PORTFOLIO_HTML.format(name=name),
                "styles.css": _PORTFOLIO_CSS,
                "script.js": _PORTFOLIO_JS,
                "README.md": f"# {name}\n\nOpen `index.html` in your browser.\n",
            }
        return {
            "index.html": _WEBSITE_HTML.format(name=name, description=description or "A website generated by JARVIS."),
            "styles.css": _WEBSITE_CSS,
            "script.js": _WEBSITE_JS,
            "README.md": f"# {name}\n\nOpen `index.html` in your browser.\n",
        }

    def _task_manager_files(self, name: str) -> dict[str, str]:
        return {
            "index.html": _TASK_HTML.format(name=name),
            "styles.css": _TASK_CSS,
            "app.js": _TASK_JS,
            "README.md": f"# {name}\n\nOpen `index.html` in your browser. Tasks are saved in localStorage.\n",
        }

    def _chatbot_files(self, name: str) -> dict[str, str]:
        return {
            "index.html": _CHATBOT_HTML.format(name=name),
            "styles.css": _CHATBOT_CSS,
            "app.js": _CHATBOT_JS,
            "README.md": f"# {name}\n\nOpen `index.html` in your browser.\n",
        }

    def delete_path(self, path: str) -> str:
        """Delete a file or folder. Returns what was deleted."""
        p = Path(path).expanduser().resolve()
        if not p.exists():
            raise ValidationError(f"Path does not exist: {path}")
        if p.is_file():
            p.unlink()
            logger.info("Deleted file: %s", p)
            return f"Deleted file: {p}"
        else:
            shutil.rmtree(p)
            logger.info("Deleted folder: %s", p)
            return f"Deleted folder: {p}"

    def move_path(self, src: str, dst: str) -> str:
        """Move or rename a file/folder. Returns new path."""
        s = Path(src).expanduser().resolve()
        d = Path(dst).expanduser().resolve()
        if not s.exists():
            raise ValidationError(f"Source does not exist: {src}")
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(s), str(d))
        logger.info("Moved %s -> %s", s, d)
        return str(d)

    def copy_path(self, src: str, dst: str) -> str:
        """Copy a file or folder. Returns destination path."""
        s = Path(src).expanduser().resolve()
        d = Path(dst).expanduser().resolve()
        if not s.exists():
            raise ValidationError(f"Source does not exist: {src}")
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.is_file():
            shutil.copy2(str(s), str(d))
        else:
            shutil.copytree(str(s), str(d), dirs_exist_ok=True)
        logger.info("Copied %s -> %s", s, d)
        return str(d)

    def check_exists(self, path: str) -> dict:
        """Check if a file/folder exists. Returns status info."""
        p = Path(path).expanduser().resolve()
        exists = p.exists()
        return {
            "path": str(p),
            "exists": exists,
            "is_file": p.is_file() if exists else False,
            "is_dir": p.is_dir() if exists else False,
            "size": p.stat().st_size if (exists and p.is_file()) else None,
        }

    async def _detect_project_environment(self, project_path: str) -> str:
        """
        Analyzes project_path to identify the dominant project type (e.g., 'python', 'nodejs', 'general').
        """
        p = Path(project_path).expanduser().resolve()
        if not p.is_dir():
            logger.warning(f"Project path '{project_path}' does not exist or is not a directory.")
            return "unknown"

        if (p / 'package.json').exists():
            return 'nodejs'
        if (p / 'pyproject.toml').exists() or (p / 'requirements.txt').exists() or (p / 'setup.py').exists():
            return 'python'
        
        return 'general'

    def _is_command_safe(self, command: list[str]) -> tuple[bool, str]:
        """
        Validates CLI command components against security risks (command injections, destructive calls).
        """
        if not command:
            return False, "Command list is empty"

        blocked_commands = {"format", "shred", "mkfs"}
        cmd_base = Path(command[0]).name.lower()
        if cmd_base in blocked_commands:
            return False, f"Command execution blocked: '{cmd_base}' is a forbidden system utility."

        if sys.platform == "win32" and cmd_base in {"del", "erase", "rd", "rmdir"}:
            if "/s" in [arg.lower() for arg in command]:
                return False, "Command execution blocked: recursive directory deletions are forbidden."

        cmd_str = " ".join(command).lower()
        if "rm" in cmd_str and ("-r" in cmd_str or "-f" in cmd_str or "--recursive" in cmd_str):
            for segment in command:
                clean_seg = segment.strip().replace("\\", "/")
                if len(clean_seg) > 1:
                    clean_seg = clean_seg.rstrip("/")
                if clean_seg in ("/", "c:", "d:"):
                    return False, "Command execution blocked: Attempting recursive deletion of root directories."

        for arg in command[1:]:
            if any(op in arg for op in ("&&", "||", "`", "$(")):
                return False, f"Command execution blocked: Suspicious command chaining operator found in argument: '{arg}'"
            if ";" in arg:
                is_python_c = (
                    Path(command[0]).name.lower() in ("python", "python.exe", "python3", sys.executable.lower())
                    and "-c" in [a.lower() for a in command]
                )
                if not is_python_c:
                    return False, f"Command execution blocked: Suspicious command chaining operator found in argument: '{arg}'"

        return True, "Safe"

    async def _execute_async_cli_command(self, command: list[str], cwd: str, timeout: int = 120) -> dict:
        """
        Executes a CLI command asynchronously within cwd.
        Captures stdout, stderr, and return_code. Implements a timeout.
        """
        cmd_str = " ".join(command)

        if self.settings.enable_command_guard:
            is_safe, reason = self._is_command_safe(command)
            if not is_safe:
                logger.warning(f"Command Guard blocked command '{cmd_str}': {reason}")
                return {
                    "command": cmd_str,
                    "return_code": -1,
                    "stdout": "",
                    "stderr": f"Error: Command blocked by Command Guard. Reason: {reason}"
                }

        logger.info(f"Executing CLI command: {cmd_str} inside {cwd}")

        try:
            if sys.platform == "win32":
                process = await asyncio.create_subprocess_exec(
                    "cmd", "/c", *command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=cwd
                )
            else:
                process = await asyncio.create_subprocess_exec(
                    command[0], *command[1:],
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=cwd
                )

            stdout_bytes, stderr_bytes = await asyncio.wait_for(process.communicate(), timeout=timeout)
            return_code = process.returncode
            stdout_data = stdout_bytes.decode('utf-8', errors='ignore').strip()
            stderr_data = stderr_bytes.decode('utf-8', errors='ignore').strip()

        except asyncio.TimeoutError:
            try:
                process.kill()
                await process.wait()
            except Exception:
                pass
            stderr_data = f"Error: Command timed out after {timeout} seconds."
            stdout_data = ""
            return_code = 124
            logger.warning(f"Command '{cmd_str}' timed out after {timeout} seconds.")
        except FileNotFoundError as e:
            stderr_data = f"Error: Command executable not found. {e}"
            stdout_data = ""
            return_code = 127
            logger.error(f"Command '{command[0]}' not found: {e}")
        except Exception as e:
            stderr_data = f"Error executing command: {e}"
            stdout_data = ""
            return_code = -2
            logger.exception(f"Unexpected error while executing command '{cmd_str}'")

        return {
            "command": cmd_str,
            "return_code": return_code,
            "stdout": stdout_data,
            "stderr": stderr_data
        }

    def _parse_cli_output(self, output: str, default_severity: str = "error") -> list[dict]:
        """
        Parses CLI output lines to extract structured errors/warnings.
        Supports formats like:
        - filename:line:message
        - filename:line:col:message
        """
        parsed_items = []
        _error_regex = re.compile(
            r"^(?P<file>(?:[a-zA-Z]:)?[^:]+):(?P<line>\d+):(?:(?P<col>\d+):)?\s*(?:(?P<severity>error|warning|note|info):)?\s*(?P<message>.*)$",
            re.IGNORECASE
        )

        for line in output.splitlines():
            line_strip = line.strip()
            if not line_strip:
                continue

            match = _error_regex.match(line_strip)
            if match:
                data = match.groupdict()
                file_path = data['file'].strip()
                line_num = int(data['line'])
                severity = data['severity'].lower() if data['severity'] else default_severity
                message = data['message'].strip()

                if "warning" in line_strip.lower() and severity == "error":
                    severity = "warning"
                elif "info" in line_strip.lower():
                    severity = "info"

                parsed_items.append({
                    "file": file_path,
                    "line": line_num,
                    "message": message,
                    "severity": severity
                })
            elif any(k in line_strip.lower() for k in ["error:", "fail", "failed", "exception", "traceback"]):
                parsed_items.append({
                    "file": "general_cli_output",
                    "line": 0,
                    "message": line_strip,
                    "severity": default_severity
                })
            elif "warning:" in line_strip.lower():
                parsed_items.append({
                    "file": "general_cli_output",
                    "line": 0,
                    "message": line_strip,
                    "severity": "warning"
                })

        return parsed_items

    async def run_project_validation(self, project_path: str) -> dict:
        """
        Runs project-specific CLI validation commands based on detected environment.
        Aggregates results and extracts structured errors/warnings.
        """
        import json
        environment = await self._detect_project_environment(project_path)
        validation_commands = []
        overall_success = True
        all_validation_results = []

        logger.info(f"Running validation for environment '{environment}' in '{project_path}'")

        p = Path(project_path).expanduser().resolve()

        if environment == 'python':
            python_bin = "python"
            if sys.platform == "win32":
                local_venv_python = p / ".venv" / "Scripts" / "python.exe"
                if local_venv_python.exists():
                    python_bin = str(local_venv_python)
            else:
                local_venv_python = p / ".venv" / "bin" / "python"
                if local_venv_python.exists():
                    python_bin = str(local_venv_python)
            validation_commands.append([python_bin, "-m", "pytest"])

        elif environment == 'nodejs':
            validation_commands.append(["npm", "test"])

        if not validation_commands:
            return {
                "success": True,
                "environment": environment,
                "validation_results": []
            }

        for cmd in validation_commands:
            result = await self._execute_async_cli_command(cmd, str(p))
            cmd_success = (result["return_code"] == 0)
            if not cmd_success:
                overall_success = False

            parsed_errors = self._parse_cli_output(result["stderr"], default_severity="error")
            parsed_warnings = self._parse_cli_output(result["stdout"], default_severity="warning")

            if not cmd_success and not parsed_errors:
                err_msg = result["stderr"] or result["stdout"] or f"Command failed with exit code {result['return_code']}"
                parsed_errors.append({
                    "file": "general_cli_output",
                    "line": 0,
                    "message": err_msg[:500],
                    "severity": "error"
                })

            all_validation_results.append({
                "command": result["command"],
                "return_code": result["return_code"],
                "stdout": result["stdout"],
                "stderr": result["stderr"],
                "parsed_errors": parsed_errors,
                "parsed_warnings": parsed_warnings
            })

        if any(res["parsed_errors"] for res in all_validation_results):
            overall_success = False

        return {
            "success": overall_success,
            "environment": environment,
            "validation_results": all_validation_results
        }

    async def send_whatsapp_message(self, recipient: str, message: str) -> dict:
        """
        Send a WhatsApp message.
        If recipient looks like a phone number, directly navigates to web.whatsapp.com/send.
        If recipient is a contact name, searches for the contact and sends.
        Falls back to opening the native Windows protocol (whatsapp://send) if automation fails.
        """
        import urllib.parse
        import sys

        clean_recipient = re.sub(r'[\s\-()]+', '', recipient)
        is_phone = bool(re.match(r'^\+?[0-9]{7,15}$', clean_recipient))

        encoded_message = urllib.parse.quote(message)

        def launch_native_protocol() -> bool:
            try:
                if sys.platform == "win32":
                    if is_phone:
                        phone_arg = clean_recipient.lstrip('+')
                        cmd = f'start "" "whatsapp://send?phone={phone_arg}&text={encoded_message}"'
                    else:
                        cmd = f'start "" "whatsapp://send?text={encoded_message}"'
                    os.system(cmd)
                    return True
            except Exception as e:
                logger.warning("Failed to launch native WhatsApp protocol: %s", e)
            return False

        if not self.settings.enable_browser_automation:
            ok = launch_native_protocol()
            return {
                "ok": ok,
                "details": "Browser automation is disabled. Launched native WhatsApp desktop application, sir.",
                "error": None if ok else "Failed to launch native app."
            }

        if self.settings.offline_mode:
            raise OfflineError("WhatsApp messaging is unavailable offline, sir.")

        from playwright.async_api import async_playwright

        profile_dir = Path.home() / "AppData" / "Roaming" / "Jarvis" / "browser_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)

        headless = self.settings.whatsapp_headless
        logged_in = False

        try:
            async with async_playwright() as p:
                context = await p.chromium.launch_persistent_context(
                    str(profile_dir),
                    headless=True,
                    args=["--disable-dev-shm-usage", "--no-sandbox"]
                )
                page = await context.new_page()
                await page.goto("https://web.whatsapp.com/", wait_until="domcontentloaded", timeout=15000)
                try:
                    await page.wait_for_selector("canvas", timeout=5000)
                    logged_in = False
                except Exception:
                    try:
                        await page.wait_for_selector("div[data-tab='3']", timeout=5000)
                        logged_in = True
                    except Exception:
                        logged_in = False
                await context.close()
        except Exception as e:
            logger.warning("Failed during headless login check: %s. Defaulting to headed mode for safety.", e)
            logged_in = False

        if not logged_in:
            logger.info("WhatsApp user is not authenticated. Launching in headed mode to scan QR code.")
            headless = False

        try:
            async with async_playwright() as p:
                context = await p.chromium.launch_persistent_context(
                    str(profile_dir),
                    headless=headless,
                    args=["--disable-dev-shm-usage", "--no-sandbox"]
                )
                page = await context.new_page()

                if not logged_in:
                    await page.goto("https://web.whatsapp.com/", timeout=60000)
                    logger.info("Awaiting QR code scan in headed window, sir...")
                    await page.wait_for_selector("div[data-tab='3']", timeout=60000)
                    logger.info("WhatsApp login detected successfully!")
                    logged_in = True

                if is_phone:
                    url = f"https://web.whatsapp.com/send?phone={clean_recipient}&text={encoded_message}"
                    await page.goto(url, timeout=45000)
                    
                    chat_input_selector = "#main div[contenteditable='true'], div[data-testid='conversation-text-input']"
                    await page.wait_for_selector(chat_input_selector, timeout=35000)
                    
                    chat_input = await page.query_selector(chat_input_selector)
                    if chat_input:
                        await chat_input.click()
                        await chat_input.fill("")
                        await chat_input.fill(message)
                        await asyncio.sleep(1)
                    
                    send_btn_selector = "span[data-icon='send'], button:has(span[data-icon='send'])"
                    await page.wait_for_selector(send_btn_selector, timeout=15000)
                    await page.click(send_btn_selector)
                    await asyncio.sleep(3)
                else:
                    if page.url != "https://web.whatsapp.com/":
                        await page.goto("https://web.whatsapp.com/", timeout=45000)
                        await page.wait_for_selector("div[data-tab='3']", timeout=30000)

                    search_selector = "div[contenteditable='true'][data-tab='3']"
                    await page.wait_for_selector(search_selector, timeout=20000)
                    await page.click(search_selector)
                    await page.fill(search_selector, "")
                    await page.fill(search_selector, recipient)
                    await page.keyboard.press("Enter")
                    await asyncio.sleep(2)

                    # Click the contact in the list
                    contact_selectors = [
                        f'span[title="{recipient}"]',
                        f'span:has-text("{recipient}")',
                        f'div[role="row"]:has-text("{recipient}")',
                        f'div[role="listitem"]:has-text("{recipient}")'
                    ]
                    
                    clicked = False
                    for selector in contact_selectors:
                        try:
                            await page.wait_for_selector(selector, timeout=5000)
                            await page.click(selector)
                            clicked = True
                            break
                        except Exception:
                            continue
                            
                    if not clicked:
                        raise Exception(f"Could not find or click contact '{recipient}' in the search list.")

                    # Wait for the main chat pane message input to appear
                    chat_input_selector = "#main div[contenteditable='true'], div[data-testid='conversation-text-input']"
                    await page.wait_for_selector(chat_input_selector, timeout=15000)
                    
                    chat_input = await page.query_selector(chat_input_selector)
                    if not chat_input:
                        raise Exception("Message input box not found in main chat pane.")

                    await chat_input.click()
                    await chat_input.fill("")
                    await chat_input.fill(message)
                    await asyncio.sleep(1)
                    
                    # Try clicking the send button first, fallback to pressing Enter
                    send_btn_selector = "span[data-icon='send'], button:has(span[data-icon='send'])"
                    try:
                        await page.wait_for_selector(send_btn_selector, timeout=5000)
                        await page.click(send_btn_selector)
                    except Exception:
                        await page.keyboard.press("Enter")
                        
                    await asyncio.sleep(3)

                await context.close()
                return {
                    "ok": True,
                    "details": f"Message successfully sent to {recipient} via automated browser session.",
                    "error": None
                }
        except Exception as e:
            logger.exception("Failed sending message via Playwright browser automation: %s", e)
            ok = launch_native_protocol()
            return {
                "ok": ok,
                "details": f"Playwright automation failed: {e}. Launched native Windows app fallback, sir.",
                "error": str(e)
            }


_WEBSITE_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name}</title>
  <link rel="stylesheet" href="styles.css" />
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
</head>
<body>
  <div class="background-glow"></div>
  <main class="shell">
    <section class="hero">
      <p class="eyebrow">Project Hub — Generated by J.A.R.V.I.S.</p>
      <h1>{name}</h1>
      <p class="description">{description}</p>
      <div class="actions">
        <button id="actionButton">Launch System</button>
      </div>
    </section>
    <section class="grid">
      <article>
        <div class="icon">⚡</div>
        <h2>High Performance</h2>
        <p>Ultra-fast static files optimized for standard web browsers.</p>
      </article>
      <article>
        <div class="icon">🎨</div>
        <h2>Premium Design</h2>
        <p>Cohesive color system, dynamic gradients, and rich aesthetics.</p>
      </article>
      <article>
        <div class="icon">🛠️</div>
        <h2>Production Ready</h2>
        <p>Pre-configured HTML5 structures, CSS variables, and interactive JS.</p>
      </article>
    </section>
  </main>
  <script src="script.js"></script>
</body>
</html>
"""

_WEBSITE_CSS = """:root {
  --bg-primary: #0a0f1d;
  --bg-secondary: rgba(16, 24, 48, 0.7);
  --border-color: rgba(0, 242, 254, 0.2);
  --text-primary: #f8fafc;
  --text-muted: #94a3b8;
  --primary: #00f2fe;
  --secondary: #4facfe;
  --accent: #f43f5e;
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: 'Outfit', sans-serif;
  color: var(--text-primary);
  background-color: var(--bg-primary);
  overflow-x: hidden;
  min-height: 100vh;
  position: relative;
}

.background-glow {
  position: absolute;
  top: -20%;
  left: 30%;
  width: 600px;
  height: 600px;
  background: radial-gradient(circle, rgba(0, 242, 254, 0.15) 0%, rgba(79, 172, 254, 0.05) 50%, transparent 100%);
  filter: blur(80px);
  z-index: -1;
  pointer-events: none;
}

.shell {
  width: min(1040px, calc(100% - 32px));
  margin: 0 auto;
  padding: 80px 0;
  display: flex;
  flex-direction: column;
  gap: 48px;
}

.hero {
  padding: 60px 48px;
  border: 1px solid var(--border-color);
  background: var(--bg-secondary);
  backdrop-filter: blur(12px);
  border-radius: 16px;
  text-align: center;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.1);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
}

.eyebrow {
  color: var(--primary);
  font-weight: 600;
  text-transform: uppercase;
  font-size: 0.85rem;
  letter-spacing: 0.2em;
}

h1 {
  font-size: clamp(2.5rem, 5vw, 4.5rem);
  font-weight: 800;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  line-height: 1.1;
}

.description {
  color: var(--text-muted);
  font-size: clamp(1rem, 2vw, 1.25rem);
  max-width: 650px;
  line-height: 1.6;
}

.actions {
  margin-top: 10px;
}

button {
  border: 0;
  border-radius: 30px;
  padding: 14px 28px;
  font-size: 1rem;
  font-weight: 600;
  color: #0b0f19;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  cursor: pointer;
  box-shadow: 0 4px 15px rgba(0, 242, 254, 0.4);
  transition: transform 0.2s, box-shadow 0.2s;
}

button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 242, 254, 0.6);
}

button:active {
  transform: translateY(0);
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 24px;
}

article {
  padding: 32px;
  border: 1px solid rgba(255, 255, 255, 0.05);
  background: rgba(255, 255, 255, 0.02);
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
  transition: transform 0.3s, border-color 0.3s;
}

article:hover {
  transform: translateY(-4px);
  border-color: var(--border-color);
}

.icon {
  font-size: 2rem;
  margin-bottom: 16px;
}

article h2 {
  font-size: 1.25rem;
  margin-bottom: 12px;
  font-weight: 600;
}

article p {
  color: var(--text-muted);
  line-height: 1.6;
}
"""

_WEBSITE_JS = """document.getElementById("actionButton").addEventListener("click", () => {
  alert("Project system initialized and operational.");
});
"""

_PORTFOLIO_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name}</title>
  <link rel="stylesheet" href="styles.css" />
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
</head>
<body>
  <div class="background-glow"></div>
  <header class="topbar">
    <strong class="logo">{name}</strong>
    <nav>
      <a href="#projects">Projects</a>
      <a href="#about">About</a>
      <a href="#contact">Contact</a>
    </nav>
  </header>

  <main>
    <section class="hero">
      <p class="eyebrow">Creative Portfolio</p>
      <h1>Hi, I build premium digital experiences.</h1>
      <p class="lead">A high-end responsive portfolio generated by JARVIS. Replace this text with your own skills, work, and story.</p>
      <a class="button" href="#projects">Explore My Work</a>
    </section>

    <section id="projects" class="section">
      <div class="section-title">
        <p class="eyebrow">Selected Work</p>
        <h2>Featured Projects</h2>
      </div>
      <div class="cards">
        <article>
          <div class="card-header">
            <h3>Enterprise Solution</h3>
            <span class="badge">Node.js</span>
          </div>
          <p>A high-performance cloud architecture built for scale, durability, and robust uptime.</p>
        </article>
        <article>
          <div class="card-header">
            <h3>AI Core Engine</h3>
            <span class="badge">Python</span>
          </div>
          <p>Local offline intelligence layer supporting natural language processing and computer automation.</p>
        </article>
        <article>
          <div class="card-header">
            <h3>Cyber Deck HUD</h3>
            <span class="badge">React</span>
          </div>
          <p>A stunning interactive cockpit dashboard rendering real-time system metrics and audio telemetry.</p>
        </article>
      </div>
    </section>

    <section id="about" class="section split">
      <div class="split-left">
        <p class="eyebrow">My Philosophy</p>
        <h2>Focused, curious, and driven by design.</h2>
      </div>
      <div class="split-right">
        <p>I build systems at the intersection of aesthetic design and logical engineering. Believer in minimal interfaces, clean code structures, and micro-interactions that make software feel alive.</p>
      </div>
    </section>

    <section id="contact" class="section contact">
      <p class="eyebrow">Get in Touch</p>
      <h2>Let's build something epic.</h2>
      <a class="contact-email" href="mailto:your-email@example.com">your-email@example.com</a>
    </section>
  </main>

  <script src="script.js"></script>
</body>
</html>
"""

_PORTFOLIO_CSS = """:root {
  --bg-primary: #0a0f1d;
  --bg-secondary: rgba(16, 24, 48, 0.7);
  --border-color: rgba(0, 242, 254, 0.2);
  --text-primary: #f8fafc;
  --text-muted: #94a3b8;
  --primary: #00f2fe;
  --secondary: #4facfe;
  --accent: #f43f5e;
}

* {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
}

body {
  margin: 0;
  font-family: 'Outfit', sans-serif;
  color: var(--text-primary);
  background-color: var(--bg-primary);
  overflow-x: hidden;
  position: relative;
}

.background-glow {
  position: absolute;
  top: -10%;
  left: 20%;
  width: 700px;
  height: 700px;
  background: radial-gradient(circle, rgba(0, 242, 254, 0.12) 0%, rgba(79, 172, 254, 0.04) 60%, transparent 100%);
  filter: blur(100px);
  z-index: -1;
  pointer-events: none;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 24px min(5vw, 64px);
  border-bottom: 1px solid var(--border-color);
  background: rgba(10, 15, 29, 0.85);
  backdrop-filter: blur(12px);
  box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
}

.logo {
  font-size: 1.25rem;
  font-weight: 800;
  letter-spacing: 0.05em;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

nav {
  display: flex;
  gap: 24px;
}

nav a {
  color: var(--text-muted);
  text-decoration: none;
  font-weight: 600;
  font-size: 0.95rem;
  transition: color 0.2s;
}

nav a:hover {
  color: var(--primary);
}

main {
  width: min(1120px, calc(100% - 32px));
  margin: 0 auto;
}

.hero {
  min-height: 80vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 24px;
  padding: 80px 0;
}

.eyebrow {
  color: var(--primary);
  font-size: 0.85rem;
  font-weight: 600;
  letter-spacing: 0.2em;
  text-transform: uppercase;
}

h1 {
  max-width: 900px;
  font-size: clamp(2.5rem, 6vw, 5rem);
  font-weight: 800;
  line-height: 1.1;
  background: linear-gradient(135deg, var(--text-primary) 30%, var(--text-muted));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.lead {
  max-width: 720px;
  color: var(--text-muted);
  font-size: clamp(1.1rem, 2vw, 1.4rem);
  line-height: 1.6;
}

.button {
  width: fit-content;
  padding: 14px 28px;
  border-radius: 30px;
  color: #0b0f19;
  font-weight: 600;
  text-decoration: none;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  box-shadow: 0 4px 15px rgba(0, 242, 254, 0.3);
  transition: transform 0.2s, box-shadow 0.2s;
}

.button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 242, 254, 0.5);
}

.section {
  padding: 80px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.section-title {
  margin-bottom: 40px;
}

.section-title h2 {
  font-size: clamp(2rem, 4vw, 3rem);
  font-weight: 800;
}

.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 24px;
}

article {
  padding: 32px;
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.01);
  box-shadow: 0 4px 30px rgba(0, 0, 0, 0.3);
  transition: transform 0.3s, border-color 0.3s;
}

article:hover {
  transform: translateY(-4px);
  border-color: var(--border-color);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

article h3 {
  font-size: 1.35rem;
  font-weight: 600;
}

.badge {
  font-size: 0.75rem;
  padding: 4px 10px;
  border-radius: 12px;
  background: rgba(0, 242, 254, 0.1);
  color: var(--primary);
  border: 1px solid rgba(0, 242, 254, 0.2);
}

article p {
  color: var(--text-muted);
  line-height: 1.6;
}

.split {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 48px;
}

.split-left h2 {
  font-size: 2.25rem;
  font-weight: 800;
}

.split-right p {
  color: var(--text-muted);
  font-size: 1.15rem;
  line-height: 1.7;
}

.contact {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
}

.contact h2 {
  font-size: clamp(2rem, 4vw, 3.5rem);
  font-weight: 800;
}

.contact-email {
  font-size: clamp(1.5rem, 3vw, 2.5rem);
  color: var(--primary);
  font-weight: 800;
  text-decoration: underline;
  transition: color 0.2s;
}

.contact-email:hover {
  color: var(--secondary);
}

@media (max-width: 768px) {
  .topbar {
    padding: 16px 24px;
  }
  .split {
    grid-template-columns: 1fr;
    gap: 24px;
  }
}
"""

_PORTFOLIO_JS = """document.querySelectorAll("a[href^='#']").forEach((link) => {
  link.addEventListener("click", (event) => {
    const target = document.querySelector(link.getAttribute("href"));
    if (!target) return;
    event.preventDefault();
    target.scrollIntoView({ behavior: "smooth" });
  });
});
"""

_TASK_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name}</title>
  <link rel="stylesheet" href="styles.css" />
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
</head>
<body>
  <div class="background-glow"></div>
  <main class="app">
    <header>
      <div>
        <p class="eyebrow">Task Engine</p>
        <h1>{name}</h1>
      </div>
      <span id="taskCount" class="badge">0 tasks</span>
    </header>

    <form id="taskForm">
      <input id="taskInput" type="text" placeholder="Initialize a task..." autocomplete="off" />
      <button type="submit">Deploy</button>
    </form>

    <section class="toolbar">
      <button type="button" data-filter="all" class="active">All</button>
      <button type="button" data-filter="active">Active</button>
      <button type="button" data-filter="done">Completed</button>
      <button type="button" id="clearDone" class="btn-clear">Purge Done</button>
    </section>

    <ul id="taskList"></ul>
  </main>
  <script src="app.js"></script>
</body>
</html>
"""

_TASK_CSS = """:root {
  --bg-primary: #0a0f1d;
  --bg-secondary: rgba(16, 24, 48, 0.7);
  --border-color: rgba(0, 242, 254, 0.2);
  --text-primary: #f8fafc;
  --text-muted: #94a3b8;
  --primary: #00f2fe;
  --secondary: #4facfe;
  --accent: #f43f5e;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  min-height: 100vh;
  font-family: 'Outfit', sans-serif;
  color: var(--text-primary);
  background-color: var(--bg-primary);
  display: grid;
  place-items: start center;
  position: relative;
  overflow-x: hidden;
}

.background-glow {
  position: absolute;
  top: -10%;
  left: 25%;
  width: 600px;
  height: 600px;
  background: radial-gradient(circle, rgba(0, 242, 254, 0.12) 0%, transparent 70%);
  filter: blur(80px);
  z-index: -1;
}

.app {
  width: min(760px, calc(100% - 32px));
  margin-top: 60px;
  padding: 32px;
  border: 1px solid var(--border-color);
  border-radius: 16px;
  background: var(--bg-secondary);
  backdrop-filter: blur(12px);
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

header {
  display: flex;
  justify-content: space-between;
  align-items: start;
  margin-bottom: 24px;
}

.eyebrow {
  margin: 0 0 8px;
  color: var(--primary);
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.15em;
  text-transform: uppercase;
}

h1 {
  margin: 0;
  font-size: 2.25rem;
  font-weight: 800;
  background: linear-gradient(135deg, #ffffff, var(--text-muted));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.badge {
  font-size: 0.8rem;
  padding: 6px 12px;
  border-radius: 20px;
  background: rgba(0, 242, 254, 0.1);
  color: var(--primary);
  border: 1px solid rgba(0, 242, 254, 0.2);
  font-weight: 600;
}

form {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

input {
  flex: 1;
  min-width: 0;
  padding: 14px 18px;
  background: rgba(10, 15, 29, 0.5);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  color: #ffffff;
  font-family: inherit;
  font-size: 1rem;
  transition: border-color 0.2s;
}

input:focus {
  outline: none;
  border-color: var(--primary);
}

button {
  padding: 12px 20px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  color: var(--primary);
  background: rgba(0, 242, 254, 0.05);
  cursor: pointer;
  font-family: inherit;
  font-weight: 600;
  transition: all 0.2s;
}

button:hover {
  background: rgba(0, 242, 254, 0.15);
  border-color: var(--primary);
}

form button {
  color: #0b0f19;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  border: 0;
}

form button:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(0, 242, 254, 0.4);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 24px;
}

.toolbar button.active {
  color: #0b0f19;
  background: var(--primary);
  border-color: var(--primary);
}

.toolbar .btn-clear {
  margin-left: auto;
  color: var(--accent);
  background: rgba(244, 63, 94, 0.05);
  border-color: rgba(244, 63, 94, 0.2);
}

.toolbar .btn-clear:hover {
  background: rgba(244, 63, 94, 0.15);
  border-color: var(--accent);
}

ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

li {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
  border: 1px solid rgba(255, 255, 255, 0.05);
  background: rgba(255, 255, 255, 0.02);
  border-radius: 8px;
  transition: border-color 0.2s;
}

li:hover {
  border-color: var(--border-color);
}

li.done {
  opacity: 0.6;
}

li.done span {
  text-decoration: line-through;
  color: var(--text-muted);
}

li input[type="checkbox"] {
  width: 18px;
  height: 18px;
  cursor: pointer;
  accent-color: var(--primary);
}

li span {
  flex: 1;
  font-size: 1.05rem;
}

li button {
  padding: 6px 12px;
  font-size: 0.85rem;
  color: var(--accent);
  background: rgba(244, 63, 94, 0.05);
  border-color: rgba(244, 63, 94, 0.2);
}

li button:hover {
  background: rgba(244, 63, 94, 0.15);
  border-color: var(--accent);
}
"""

_TASK_JS = """const form = document.getElementById("taskForm");
const input = document.getElementById("taskInput");
const list = document.getElementById("taskList");
const count = document.getElementById("taskCount");
const clearDone = document.getElementById("clearDone");
const filterButtons = document.querySelectorAll("[data-filter]");

let tasks = JSON.parse(localStorage.getItem("jarvisTasks") || "[]");
let filter = "all";

function save() {
  localStorage.setItem("jarvisTasks", JSON.stringify(tasks));
}

function render() {
  list.innerHTML = "";
  const visible = tasks.filter((task) => {
    if (filter === "active") return !task.done;
    if (filter === "done") return task.done;
    return true;
  });

  for (const task of visible) {
    const item = document.createElement("li");
    item.className = task.done ? "done" : "";
    item.innerHTML = `
      <input type="checkbox" ${task.done ? "checked" : ""} />
      <span>${task.title}</span>
      <button type="button">Delete</button>
    `;
    item.querySelector("input").addEventListener("change", () => {
      task.done = !task.done;
      save();
      render();
    });
    item.querySelector("button").addEventListener("click", () => {
      tasks = tasks.filter((entry) => entry.id !== task.id);
      save();
      render();
    });
    list.appendChild(item);
  }

  count.textContent = `${tasks.length} task${tasks.length === 1 ? "" : "s"}`;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const title = input.value.trim();
  if (!title) return;
  tasks.unshift({ id: crypto.randomUUID(), title, done: false });
  input.value = "";
  save();
  render();
});

filterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    filterButtons.forEach((entry) => entry.classList.remove("active"));
    button.classList.add("active");
    filter = button.dataset.filter;
    render();
  });
});

clearDone.addEventListener("click", () => {
  tasks = tasks.filter((task) => !task.done);
  save();
  render();
});

render();
"""

_CHATBOT_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name}</title>
  <link rel="stylesheet" href="styles.css" />
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
</head>
<body>
  <div class="background-glow"></div>
  <main class="chat">
    <header>
      <p class="eyebrow">Interactive Bot</p>
      <h1>{name}</h1>
    </header>
    <section id="messages" aria-live="polite"></section>
    <form id="chatForm">
      <input id="messageInput" placeholder="Interface query sequence..." autocomplete="off" />
      <button type="submit">Transmit</button>
    </form>
  </main>
  <script src="app.js"></script>
</body>
</html>
"""

_CHATBOT_CSS = """:root {
  --bg-primary: #0a0f1d;
  --bg-secondary: rgba(16, 24, 48, 0.7);
  --border-color: rgba(0, 242, 254, 0.2);
  --text-primary: #f8fafc;
  --text-muted: #94a3b8;
  --primary: #00f2fe;
  --secondary: #4facfe;
  --accent: #f43f5e;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  min-height: 100vh;
  display: grid;
  place-items: center;
  font-family: 'Outfit', sans-serif;
  color: var(--text-primary);
  background-color: var(--bg-primary);
  position: relative;
  overflow: hidden;
}

.background-glow {
  position: absolute;
  top: -20%;
  left: 20%;
  width: 700px;
  height: 700px;
  background: radial-gradient(circle, rgba(0, 242, 254, 0.12) 0%, transparent 70%);
  filter: blur(90px);
  z-index: -1;
}

.chat {
  width: min(720px, calc(100% - 32px));
  height: min(760px, calc(100vh - 48px));
  display: flex;
  flex-direction: column;
  border: 1px solid var(--border-color);
  border-radius: 16px;
  background: var(--bg-secondary);
  backdrop-filter: blur(12px);
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.05);
  overflow: hidden;
}

header {
  padding: 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

header p {
  margin: 0 0 6px;
  color: var(--primary);
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.15em;
  text-transform: uppercase;
}

header h1 {
  margin: 0;
  font-size: 1.75rem;
  font-weight: 800;
}

#messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.bubble {
  max-width: 75%;
  padding: 14px 18px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.05);
  line-height: 1.5;
  color: #e2e8f0;
}

.bubble.user {
  align-self: flex-end;
  color: #0b0f19;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  border: 0;
  box-shadow: 0 4px 15px rgba(0, 242, 254, 0.3);
  font-weight: 600;
}

form {
  display: flex;
  gap: 12px;
  padding: 20px 24px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

input {
  flex: 1;
  min-width: 0;
  padding: 14px 18px;
  background: rgba(10, 15, 29, 0.5);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  color: #ffffff;
  font-family: inherit;
  font-size: 1rem;
}

input:focus {
  outline: none;
  border-color: var(--primary);
}

button {
  padding: 12px 24px;
  border: 0;
  border-radius: 8px;
  color: #0b0f19;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  cursor: pointer;
  font-family: inherit;
  font-weight: 600;
  transition: all 0.2s;
}

button:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(0, 242, 254, 0.4);
}
"""

_CHATBOT_JS = """const form = document.getElementById("chatForm");
const input = document.getElementById("messageInput");
const messages = document.getElementById("messages");

const replies = [
  { match: /hello|hi|hey/i, text: "Hello, sir. Operational protocols active." },
  { match: /help|what can you do/i, text: "I can process interface calculations, log notes, or assist with automation sequence testing." },
  { match: /time/i, text: () => `Interface time is currently ${new Date().toLocaleTimeString()}.` },
  { match: /date/i, text: () => `Interface calendar date: ${new Date().toLocaleDateString()}.` },
];

function addMessage(text, role = "bot") {
  const bubble = document.createElement("div");
  bubble.className = `bubble ${role}`;
  bubble.textContent = text;
  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
}

function getReply(text) {
  const found = replies.find((reply) => reply.match.test(text));
  if (!found) return "Query unhandled. Please append conversational scripts inside app.js.";
  return typeof found.text === "function" ? found.text() : found.text;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  addMessage(text, "user");
  input.value = "";
  setTimeout(() => addMessage(getReply(text)), 250);
});

addMessage("Systems initialized. Standard chat protocols active.");
"""

_PYTHON_CALCULATOR = """# JARVIS Calculator - generated with if-else logic
def main() -> None:
    print("====================================")
    print("        JARVIS CLI CALCULATOR       ")
    print("====================================")
    print("Select an operation:")
    print("1. Add (+)")
    print("2. Subtract (-)")
    print("3. Multiply (*)")
    print("4. Divide (/)")
    print("Type 'q' or 'exit' to quit.")
    print("------------------------------------")

    while True:
        choice = input("Enter choice (1-4) or exit: ").strip().lower()
        if choice in {"q", "exit", "quit"}:
            print("Goodbye, sir.")
            break

        if choice not in {"1", "2", "3", "4"}:
            print("Invalid input! Please select a valid operation (1-4).")
            continue

        try:
            num1 = float(input("Enter first number: "))
            num2 = float(input("Enter second number: "))
        except ValueError:
            print("Invalid number format! Please enter numeric values.")
            continue

        if choice == "1":
            print(f"Result: {num1} + {num2} = {num1 + num2}")
        elif choice == "2":
            print(f"Result: {num1} - {num2} = {num1 - num2}")
        elif choice == "3":
            print(f"Result: {num1} * {num2} = {num1 * num2}")
        elif choice == "4":
            if num2 == 0:
                print("Error: Division by zero is not allowed.")
            else:
                print(f"Result: {num1} / {num2} = {num1 / num2}")
        print("------------------------------------")


if __name__ == "__main__":
    main()
"""

_CPP_CALCULATOR = """#include <iostream>
#include <string>

using namespace std;

int main() {
    cout << "====================================" << endl;
    cout << "        JARVIS C++ CALCULATOR       " << endl;
    cout << "====================================" << endl;
    cout << "Select an operation:" << endl;
    cout << "1. Add (+)" << endl;
    cout << "2. Subtract (-)" << endl;
    cout << "3. Multiply (*)" << endl;
    cout << "4. Divide (/)" << endl;
    cout << "Type 'q' or 'exit' to quit." << endl;
    cout << "------------------------------------" << endl;

    while (true) {
        string choice;
        cout << "Enter choice (1-4) or exit: ";
        cin >> choice;

        if (choice == "q" || choice == "exit" || choice == "quit") {
            cout << "Goodbye, sir." << endl;
            break;
        }

        if (choice != "1" && choice != "2" && choice != "3" && choice != "4") {
            cout << "Invalid input! Please select a valid operation (1-4)." << endl;
            continue;
        }

        double num1, num2;
        cout << "Enter first number: ";
        if (!(cin >> num1)) {
            cout << "Invalid input!" << endl;
            cin.clear();
            cin.ignore(10000, '\n');
            continue;
        }
        cout << "Enter second number: ";
        if (!(cin >> num2)) {
            cout << "Invalid input!" << endl;
            cin.clear();
            cin.ignore(10000, '\n');
            continue;
        }

        if (choice == "1") {
            cout << "Result: " << num1 << " + " << num2 << " = " << (num1 + num2) << endl;
        } else if (choice == "2") {
            cout << "Result: " << num1 << " - " << num2 << " = " << (num1 - num2) << endl;
        } else if (choice == "3") {
            cout << "Result: " << num1 << " * " << num2 << " = " << (num1 * num2) << endl;
        } else if (choice == "4") {
            if (num2 == 0) {
                cout << "Error: Division by zero is not allowed." << endl;
            } else {
                cout << "Result: " << num1 << " / " << num2 << " = " << (num1 / num2) << endl;
            }
        }
        cout << "------------------------------------" << endl;
    }
    return 0;
}
"""

_JAVA_CALCULATOR = """import java.util.Scanner;

public class Calculator {
    public static void main(String[] args) {
        Scanner scanner = new Scanner(System.in);
        System.out.println("====================================");
        System.out.println("       JARVIS JAVA CALCULATOR       ");
        System.out.println("====================================");
        System.out.println("Select an operation:");
        System.out.println("1. Add (+)");
        System.out.println("2. Subtract (-)");
        System.out.println("3. Multiply (*)");
        System.out.println("4. Divide (/)");
        System.out.println("Type 'q' or 'exit' to quit.");
        System.out.println("------------------------------------");

        while (true) {
            System.out.print("Enter choice (1-4) or exit: ");
            String choice = scanner.next().trim().toLowerCase();

            if (choice.equals("q") || choice.equals("exit") || choice.equals("quit")) {
                System.out.println("Goodbye, sir.");
                break;
            }

            if (!choice.equals("1") && !choice.equals("2") && !choice.equals("3") && !choice.equals("4")) {
                System.out.println("Invalid input! Please select a valid operation (1-4).");
                continue;
            }

            try {
                System.out.print("Enter first number: ");
                double num1 = scanner.nextDouble();
                System.out.print("Enter second number: ");
                double num2 = scanner.nextDouble();

                if (choice.equals("1")) {
                    System.out.println("Result: " + num1 + " + " + num2 + " = " + (num1 + num2));
                } else if (choice.equals("2")) {
                    System.out.println("Result: " + num1 + " - " + num2 + " = " + (num1 - num2));
                } else if (choice.equals("3")) {
                    System.out.println("Result: " + num1 + " * " + num2 + " = " + (num1 * num2));
                } else if (choice.equals("4")) {
                    if (num2 == 0) {
                        System.out.println("Error: Division by zero is not allowed.");
                    } else {
                        System.out.println("Result: " + num1 + " / " + num2 + " = " + (num1 / num2));
                    }
                }
            } catch (Exception e) {
                System.out.println("Invalid number format! Please try again.");
                scanner.nextLine(); // Clear scanner buffer
            }
            System.out.println("------------------------------------");
        }
        scanner.close();
    }
}
"""

_PYTHON_SCRIPT = """def main() -> None:
    print("{description}")


if __name__ == "__main__":
    main()
"""
