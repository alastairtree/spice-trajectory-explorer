#!/usr/bin/env python3
"""
SPICE Kernel Manager - Automatic downloading and management of SPICE kernels

This module handles automatic downloading of SPICE kernels from NASA NAIF servers
when they are not available locally.
"""

import os
import sys
import hashlib
from pathlib import Path
from typing import Optional, Dict, List
from urllib.request import urlretrieve
from urllib.error import URLError, HTTPError


# NASA NAIF kernel repository base URLs
NAIF_BASE_URL = "https://naif.jpl.nasa.gov/pub/naif"
GENERIC_KERNELS_URL = f"{NAIF_BASE_URL}/generic_kernels"

# Kernel definitions with their download URLs and descriptions
KERNEL_CATALOG: Dict[str, Dict] = {
    # Leapseconds kernels (LSK)
    "naif0012.tls": {
        "url": f"{GENERIC_KERNELS_URL}/lsk/naif0012.tls",
        "type": "lsk",
        "description": "Leapseconds kernel for time conversions",
        "required": True,
    },
    # Planetary constants kernels (PCK)
    "pck00010.tpc": {
        "url": f"{GENERIC_KERNELS_URL}/pck/pck00010.tpc",
        "type": "pck",
        "description": "Planetary constants kernel",
        "required": True,
    },
    "pck00011.tpc": {
        "url": f"{GENERIC_KERNELS_URL}/pck/pck00011.tpc",
        "type": "pck",
        "description": "Planetary constants kernel (newer version)",
        "required": False,
    },
    # Planetary ephemeris kernels (SPK)
    "de430.bsp": {
        "url": f"{GENERIC_KERNELS_URL}/spk/planets/de430.bsp",
        "type": "spk",
        "description": "Planetary ephemeris (Sun, Earth, etc.) - 128MB+",
        "required": True,
        "size_warning": True,
    },
    "de440.bsp": {
        "url": f"{GENERIC_KERNELS_URL}/spk/planets/de440.bsp",
        "type": "spk",
        "description": "Planetary ephemeris (newer, larger)",
        "required": False,
        "size_warning": True,
    },
    # Frame kernels (FK) - needed for GSE and other frames
    "earth_assoc_itrf93.tf": {
        "url": f"{GENERIC_KERNELS_URL}/fk/planets/earth_assoc_itrf93.tf",
        "type": "fk",
        "description": "Earth association frame kernel for ITRF93",
        "required": False,
    },
    # Earth high-precision PCK for orientation
    "earth_000101_241002_240710.bpc": {
        "url": f"{GENERIC_KERNELS_URL}/pck/earth_000101_241002_240710.bpc",
        "type": "bpc",
        "description": "Earth high-precision orientation (binary PCK)",
        "required": False,
    },
    # Heliospheric frame kernels - for RTN and related frames
    "heliospheric_v004u.tf": {
        "url": f"{NAIF_BASE_URL}/pds/heliospheric/kernels/fk/heliospheric_v004u.tf",
        "type": "fk",
        "description": "Heliospheric coordinate frame definitions",
        "required": False,
    },
}

# Kernels required for specific coordinate frames
FRAME_KERNEL_REQUIREMENTS: Dict[str, List[str]] = {
    "J2000": ["naif0012.tls", "pck00010.tpc", "de430.bsp"],
    "ECLIPJ2000": ["naif0012.tls", "pck00010.tpc", "de430.bsp"],
    "GSE": ["naif0012.tls", "pck00010.tpc", "de430.bsp"],
    "GSM": ["naif0012.tls", "pck00010.tpc", "de430.bsp"],
    "RTN": ["naif0012.tls", "pck00010.tpc", "de430.bsp"],
    "HCI": ["naif0012.tls", "pck00010.tpc", "de430.bsp"],
    "HAE": ["naif0012.tls", "pck00010.tpc", "de430.bsp"],
}


class KernelManager:
    """Manages SPICE kernel downloads and loading."""

    def __init__(self, kernel_dir: Optional[str] = None, verbose: bool = True):
        """
        Initialize the kernel manager.

        Args:
            kernel_dir: Directory to store kernels. Defaults to current directory.
            verbose: Whether to print progress messages.
        """
        self.kernel_dir = Path(kernel_dir) if kernel_dir else Path.cwd()
        self.verbose = verbose
        self.downloaded_kernels: List[str] = []

    def _log(self, message: str) -> None:
        """Print a message if verbose mode is enabled."""
        if self.verbose:
            print(message)

    def kernel_exists(self, kernel_name: str) -> bool:
        """Check if a kernel file exists locally."""
        kernel_path = self.kernel_dir / kernel_name
        return kernel_path.exists() and kernel_path.stat().st_size > 0

    def get_kernel_path(self, kernel_name: str) -> Path:
        """Get the full path to a kernel file."""
        return self.kernel_dir / kernel_name

    def download_kernel(
        self, kernel_name: str, force: bool = False
    ) -> Optional[Path]:
        """
        Download a kernel from NASA NAIF if not already present.

        Args:
            kernel_name: Name of the kernel to download.
            force: Force re-download even if file exists.

        Returns:
            Path to the downloaded kernel, or None if download failed.
        """
        kernel_path = self.get_kernel_path(kernel_name)

        # Check if already exists
        if not force and self.kernel_exists(kernel_name):
            self._log(f"  [OK] {kernel_name} already exists")
            return kernel_path

        # Look up kernel info
        if kernel_name not in KERNEL_CATALOG:
            self._log(f"  [ERROR] Unknown kernel: {kernel_name}")
            self._log(f"          Available kernels: {list(KERNEL_CATALOG.keys())}")
            return None

        kernel_info = KERNEL_CATALOG[kernel_name]
        url = kernel_info["url"]

        # Warn about large files
        if kernel_info.get("size_warning"):
            self._log(f"  [INFO] {kernel_name} is a large file, download may take a while...")

        self._log(f"  [DOWNLOADING] {kernel_name} from NASA NAIF...")
        self._log(f"                URL: {url}")

        try:
            # Create progress callback
            def progress_hook(block_num, block_size, total_size):
                if total_size > 0:
                    percent = min(100, (block_num * block_size * 100) // total_size)
                    downloaded_mb = (block_num * block_size) / (1024 * 1024)
                    total_mb = total_size / (1024 * 1024)
                    sys.stdout.write(
                        f"\r                Progress: {percent}% ({downloaded_mb:.1f}/{total_mb:.1f} MB)"
                    )
                    sys.stdout.flush()

            urlretrieve(url, kernel_path, reporthook=progress_hook if self.verbose else None)

            if self.verbose:
                print()  # New line after progress

            self._log(f"  [OK] Downloaded {kernel_name}")
            self.downloaded_kernels.append(kernel_name)
            return kernel_path

        except HTTPError as e:
            self._log(f"  [ERROR] HTTP error downloading {kernel_name}: {e}")
            return None
        except URLError as e:
            self._log(f"  [ERROR] URL error downloading {kernel_name}: {e}")
            return None
        except Exception as e:
            self._log(f"  [ERROR] Failed to download {kernel_name}: {e}")
            return None

    def ensure_kernels(
        self, kernel_names: List[str], force: bool = False
    ) -> bool:
        """
        Ensure all specified kernels are available, downloading if necessary.

        Args:
            kernel_names: List of kernel names to ensure are available.
            force: Force re-download even if files exist.

        Returns:
            True if all kernels are available, False otherwise.
        """
        self._log("Checking required SPICE kernels...")
        all_available = True

        for kernel_name in kernel_names:
            path = self.download_kernel(kernel_name, force=force)
            if path is None:
                all_available = False

        if self.downloaded_kernels:
            self._log(f"\nDownloaded {len(self.downloaded_kernels)} new kernel(s)")

        return all_available

    def ensure_kernels_for_frame(
        self, frame: str, force: bool = False
    ) -> bool:
        """
        Ensure all kernels required for a specific coordinate frame are available.

        Args:
            frame: Coordinate frame name (e.g., 'J2000', 'GSE', 'GSM', 'RTN').
            force: Force re-download even if files exist.

        Returns:
            True if all required kernels are available, False otherwise.
        """
        frame_upper = frame.upper()

        if frame_upper not in FRAME_KERNEL_REQUIREMENTS:
            self._log(f"Warning: Unknown frame '{frame}', using default kernel set")
            kernel_names = FRAME_KERNEL_REQUIREMENTS["J2000"]
        else:
            kernel_names = FRAME_KERNEL_REQUIREMENTS[frame_upper]

        self._log(f"Ensuring kernels for {frame_upper} frame...")
        return self.ensure_kernels(kernel_names, force=force)

    def get_required_kernels(self, frame: str = "J2000") -> List[str]:
        """
        Get list of kernel names required for a specific frame.

        Args:
            frame: Coordinate frame name.

        Returns:
            List of required kernel names.
        """
        frame_upper = frame.upper()
        return FRAME_KERNEL_REQUIREMENTS.get(
            frame_upper, FRAME_KERNEL_REQUIREMENTS["J2000"]
        )

    def list_available_kernels(self) -> List[str]:
        """List all kernels available in the catalog."""
        return list(KERNEL_CATALOG.keys())

    def list_local_kernels(self) -> List[str]:
        """List all kernels present locally."""
        local = []
        for kernel_name in KERNEL_CATALOG:
            if self.kernel_exists(kernel_name):
                local.append(kernel_name)
        return local

    def get_kernel_info(self, kernel_name: str) -> Optional[Dict]:
        """Get information about a specific kernel."""
        return KERNEL_CATALOG.get(kernel_name)


def ensure_base_kernels(kernel_dir: Optional[str] = None, verbose: bool = True) -> bool:
    """
    Convenience function to ensure base kernels are available.

    Args:
        kernel_dir: Directory to store kernels.
        verbose: Whether to print progress.

    Returns:
        True if all base kernels are available.
    """
    manager = KernelManager(kernel_dir=kernel_dir, verbose=verbose)
    base_kernels = ["naif0012.tls", "pck00010.tpc", "de430.bsp"]
    return manager.ensure_kernels(base_kernels)


def ensure_frame_kernels(
    frame: str, kernel_dir: Optional[str] = None, verbose: bool = True
) -> bool:
    """
    Convenience function to ensure kernels for a specific frame are available.

    Args:
        frame: Coordinate frame name.
        kernel_dir: Directory to store kernels.
        verbose: Whether to print progress.

    Returns:
        True if all required kernels are available.
    """
    manager = KernelManager(kernel_dir=kernel_dir, verbose=verbose)
    return manager.ensure_kernels_for_frame(frame)


if __name__ == "__main__":
    # Test/demo the kernel manager
    print("SPICE Kernel Manager")
    print("=" * 60)

    manager = KernelManager()

    print("\nAvailable kernels in catalog:")
    for name in manager.list_available_kernels():
        info = manager.get_kernel_info(name)
        status = "[LOCAL]" if manager.kernel_exists(name) else "[REMOTE]"
        print(f"  {status} {name}: {info['description']}")

    print("\nLocal kernels:")
    local = manager.list_local_kernels()
    if local:
        for name in local:
            print(f"  - {name}")
    else:
        print("  (none)")

    print("\nTo download base kernels, run:")
    print("  from kernel_manager import ensure_base_kernels")
    print("  ensure_base_kernels()")
