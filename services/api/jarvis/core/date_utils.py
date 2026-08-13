from datetime import datetime, date
from typing import Union

# Utility functions for date and time operations

def format_datetime_standard(dt_obj: Union[datetime, date]) -> str:
    """
    Formats a datetime or date object into a standard 'YYYY-MM-DD HH:MM:SS' string.
    If a date object is provided, the time defaults to 00:00:00.

    Args:
        dt_obj (Union[datetime, date]): The datetime or date object to format.

    Returns:
        str: The formatted datetime string.
    """
    if isinstance(dt_obj, date) and not isinstance(dt_obj, datetime):
        # Convert date object to datetime at midnight
        dt_obj = datetime(dt_obj.year, dt_obj.month, dt_obj.day, 0, 0, 0)
    elif not isinstance(dt_obj, datetime):
        raise TypeError("Input must be a datetime.datetime or datetime.date object.")

    return dt_obj.strftime("%Y-%m-%d %H:%M:%S")

# Unit tests
def run_tests():
    print("Running tests for date_utils.py...")

    # Test Case 1: Standard datetime object
    dt1 = datetime(2023, 10, 27, 14, 35, 10)
    expected1 = "2023-10-27 14:35:10"
    result1 = format_datetime_standard(dt1)
    assert result1 == expected1, f"Test 1 Failed: Expected '{expected1}', Got '{result1}'"
    print(f"Test 1 Passed: {result1}")

    # Test Case 2: Datetime object at midnight
    dt2 = datetime(2024, 1, 1, 0, 0, 0)
    expected2 = "2024-01-01 00:00:00"
    result2 = format_datetime_standard(dt2)
    assert result2 == expected2, f"Test 2 Failed: Expected '{expected2}', Got '{result2}'"
    print(f"Test 2 Passed: {result2}")

    # Test Case 3: Date object (should default time to 00:00:00)
    d3 = date(2023, 10, 27)
    expected3 = "2023-10-27 00:00:00"
    result3 = format_datetime_standard(d3)
    assert result3 == expected3, f"Test 3 Failed: Expected '{expected3}', Got '{result3}'"
    print(f"Test 3 Passed: {result3}")

    # Test Case 4: Another datetime object with different time
    dt4 = datetime(2022, 5, 15, 9, 5, 2)
    expected4 = "2022-05-15 09:05:02"
    result4 = format_datetime_standard(dt4)
    assert result4 == expected4, f"Test 4 Failed: Expected '{expected4}', Got '{result4}'"
    print(f"Test 4 Passed: {result4}")

    # Test Case 5: Invalid input type (expecting TypeError)
    try:
        format_datetime_standard("not a date")
        assert False, "Test 5 Failed: Expected TypeError for invalid input, but none was raised."
    except TypeError as e:
        assert "Input must be a datetime.datetime or datetime.date object." in str(e), \
            f"Test 5 Failed: Unexpected TypeError message: {e}"
        print("Test 5 Passed: Handled invalid input type correctly.")
    except Exception as e:
        assert False, f"Test 5 Failed: Expected TypeError, but got {type(e).__name__}: {e}"


    print("\nAll tests passed!")

if __name__ == "__main__":
    run_tests()