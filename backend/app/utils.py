"""Utility functions for file handling."""


def validate_file_extension(filename: str) -> bool:
    """Check if file has a supported extension."""
    return filename.endswith('.nii.gz') or filename.endswith('.mha')


def get_file_extension(filename: str) -> str:
    """Extract file extension, handling compound extensions like .nii.gz."""
    if filename.endswith('.nii.gz'):
        return '.nii.gz'
    elif filename.endswith('.mha'):
        return '.mha'
    return ''
