from colorama import Fore

from app.utils.colours import (
    get_service_colour,
    get_user_colour,
    get_severity_colour,
    get_status_code_colour
)


TABLE_INDENT = "    "


def http_display_values(
        method: str | None,
        path: str | None,
        status_code: int | str | None
) -> tuple[str, str, int | str]:
    """
    Supply printable defaults for optional HTTP fields.

    Args:
        method (str | None): Recorded request method.
        path (str | None): Recorded request path.
        status_code (int | str | None): Status as supplied by the entry.

    Returns:
        tuple[str, str, int | str]: Method, path and code before colour formatting.
    """
    code = "-" if status_code is None else status_code
    return method or "-", path or "-", code


def format_service_column(
        service: str | None,
        width: int | str,
        align: str = "<"
        ) -> str:
    """
    Formats a service column with service-specific colour.

    Args:
        service (str | None): Service name such as SSH, FTP, or HTTP.
        width (int | str): Column width, or END for the final column.
        align (str): Alignment direction.
            Defaults to "<".

    Returns:
        str: Colour-formatted service column.
    """

    service_text = (
        service or "UNKNOWN"
    ).upper()

    return (
        get_service_colour(service_text)
        + format_column(service_text, width, align)
        + Fore.RESET
    )


def format_user_column(
        user: str | None,
        width: int | str,
        align: str = "<"
        ) -> str:
    """
    Formats the username column with user-specific colour.

    Args:
        user (str | None): Username name such as root, admin, or guest.
        width (int | str): Column width
        align (str): Alignment direction.
            Defaults to "<".

    Returns:
        str: Colour-formatted user column.
    """

    user_text = (
        user or "unknown"
    ).lower()

    return (
        get_user_colour(user_text)
        + format_column(user_text, width, align)
        + Fore.RESET
    )


def format_severity_column(
        severity: str | None,
        width: int | str,
        align: str = "<"
        ) -> str:
    """
    Formats the severity column with user-specific colour.

    Args:
        severity (str | None): Severity name such as "HIGH", "MEDIUM", "LOW"
            or "NONE".
        width (int | str): Column width
        align (str): Alignment direction.
            Defaults to "<".

    Returns:
        str: Colour-formatted severity column.
    """

    severity_text = (
        severity or "UNKNOWN"
    ).upper()

    return (
        get_severity_colour(severity_text)
        + format_column(severity_text, width, align)
        + Fore.RESET
    )


def format_status_code_column(
        status_code: int | str | None,
        width: int | str,
        align: str = "^"
        ) -> str:
    """
    Formats an HTTP status code column with status-code-specific colour.

    Args:
        status_code (int | str | None): HTTP status code such as 200, 401,
            or None when no status code is available.
        width (int | str): Column width.
        align (str): Alignment direction.
            Defaults to "^".

    Returns:
        str: Colour-formatted HTTP status code column.
    """

    if status_code is None or status_code == "-":

        return (
            format_column("-", width, align)
            + Fore.RESET
        )

    try:

        status_code_value = int(status_code)

    except (ValueError, TypeError):

        return (
            format_column("-", width, align)
            + Fore.RESET
        )

    return (
        get_status_code_colour(status_code_value)
        + format_column(status_code_value, width, align)
        + Fore.RESET
    )


def format_column(
        value,
        width: int | str,
        align="<"
        ) -> str:
    """
    Formats a value into a table column.

    If width is "END", the value is returned without fixed-width padding. This is
    useful for the final column in a table where no extra spacing is needed.

    Args:
        value: Value to display inside the column.
        width (int | str): Width of the formatted column, or "END" for the final
            unpadded column.
        align (str): Alignment character used by Python string formatting.
            Defaults to "<".

    Returns:
        str: Formatted column string.
    """

    value = str(value)

    if isinstance(width, str) and width.upper() == "END":

        return value

    return f"{value:{align}{width}}"


def print_table_header(
    columns: list[tuple]
) -> None:
    """
    Prints a formatted table header for CLI output.

    Builds a header row from column definitions and prints a separator line
    underneath. Each column can include a title, width, and optional alignment.
    Use "END" as the width for the final column to avoid unnecessary padding.

    Args:
        columns (list[tuple]): Table column definitions. Each tuple should contain
            a column title and width, with an optional alignment value.

    Returns:
        None
    """

    header_row = TABLE_INDENT

    separator_length = 0

    for column in columns:

        if len(column) == 3:
            header, width, align = column

        else:
            header, width = column
            align = "<"

        header_row += format_column(
            header,
            width,
            align
        )

        if isinstance(width, str) and width.upper() == "END":

            separator_length += len(str(header))

        else:

            separator_length += width

    print(
        Fore.CYAN
        + header_row
    )

    print(
        TABLE_INDENT
        + Fore.LIGHTBLACK_EX
        + "-" * separator_length
    )
