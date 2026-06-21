"""Custom exception classes for the AI-Powered Resume Screening System."""


class ResumeScreeningError(Exception):
    """Base exception class for all errors in the Resume Screening System."""

    pass


class FileSizeError(ResumeScreeningError):
    """Exception raised when a resume file size exceeds the configured limit."""

    pass


class UnsupportedFormatError(ResumeScreeningError):
    """Exception raised when an unsupported file format is provided."""

    pass


class CorruptFileError(ResumeScreeningError):
    """Exception raised when a file cannot be read because it is corrupt or password-protected."""

    pass


class NotFoundError(ResumeScreeningError):
    """Exception raised when a requested resource (e.g., job role, resume) does not exist."""

    pass
