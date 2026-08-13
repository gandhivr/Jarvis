"""
Core mathematical utility functions for JARVIS.
"""

import unittest

def add(a: float, b: float) -> float:
    """
    Adds two numbers.

    Args:
        a: The first number.
        b: The second number.

    Returns:
        The sum of a and b.
    """
    return a + b

def subtract(a: float, b: float) -> float:
    """
    Subtracts the second number from the first.

    Args:
        a: The first number (minuend).
        b: The second number (subtrahend).

    Returns:
        The difference of a and b.
    """
    return a - b

def multiply(a: float, b: float) -> float:
    """
    Multiplies two numbers.

    Args:
        a: The first number.
        b: The second number.

    Returns:
        The product of a and b.
    """
    return a * b

def divide(a: float, b: float) -> float:
    """
    Divides the first number by the second.

    Args:
        a: The numerator.
        b: The denominator.

    Returns:
        The quotient of a and b.

    Raises:
        ValueError: If the denominator b is zero.
    """
    if b == 0:
        raise ValueError("Cannot divide by zero.")
    return a / b

class TestMathUtils(unittest.TestCase):
    """
    Unit tests for the math_utils module.
    """

    def test_add(self):
        self.assertEqual(add(5, 3), 8)
        self.assertEqual(add(-1, 1), 0)
        self.assertEqual(add(0, 0), 0)
        self.assertEqual(add(2.5, 1.5), 4.0)
        self.assertEqual(add(-2.5, -1.5), -4.0)

    def test_subtract(self):
        self.assertEqual(subtract(5, 3), 2)
        self.assertEqual(subtract(3, 5), -2)
        self.assertEqual(subtract(0, 0), 0)
        self.assertEqual(subtract(10, -5), 15)
        self.assertEqual(subtract(4.0, 1.5), 2.5)
        self.assertEqual(subtract(-5, -2), -3)

    def test_multiply(self):
        self.assertEqual(multiply(5, 3), 15)
        self.assertEqual(multiply(-1, 5), -5)
        self.assertEqual(multiply(0, 10), 0)
        self.assertEqual(multiply(2.5, 2), 5.0)
        self.assertEqual(multiply(-2.0, -3.0), 6.0)

    def test_divide(self):
        self.assertEqual(divide(6, 3), 2)
        self.assertEqual(divide(10, 2.5), 4.0)
        self.assertEqual(divide(-10, 5), -2)
        self.assertEqual(divide(0, 5), 0)
        self.assertEqual(divide(5, -2), -2.5)
        with self.assertRaises(ValueError):
            divide(5, 0)
        with self.assertRaises(ValueError):
            divide(0, 0)

if __name__ == "__main__":
    unittest.main()