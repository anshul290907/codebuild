from PIL import Image
from pathlib import Path


SUPPORTED_FORMATS = [
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff"
]


def inspect_image(image_path: str):

    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError("Image not found.")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported image format.")

    with Image.open(path) as image:

        return {
            "filename": path.name,
            "format": image.format,
            "width": image.width,
            "height": image.height,
            "mode": image.mode,
            "file_size_bytes": path.stat().st_size
        }


def validate_image(image_path: str):

    metadata = inspect_image(image_path)

    if metadata["width"] < 64 or metadata["height"] < 64:
        raise ValueError("Image resolution is too small.")

    return {
        "valid": True,
        "metadata": metadata
    }