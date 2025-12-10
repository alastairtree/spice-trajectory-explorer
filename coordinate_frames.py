#!/usr/bin/env python3
"""
Coordinate Frame Transformations for Heliophysics Applications

This module provides transformations between various coordinate frames used in
heliophysics and space physics, including:

- J2000: Earth Mean Equator and Equinox of J2000 (inertial)
- ECLIPJ2000: Ecliptic coordinates with J2000 equinox (inertial)
- GSE: Geocentric Solar Ecliptic
- GSM: Geocentric Solar Magnetospheric
- RTN: Radial-Tangential-Normal (spacecraft-centered)
- HCI: Heliocentric Inertial
- HAE: Heliocentric Aries Ecliptic

References:
- Hapgood, M.A. (1992), Space physics coordinate transformations: A user guide
- Russell, C.T. (1971), Geophysical coordinate transformations
"""

import numpy as np
from typing import Tuple, Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
import spiceypy as spice


# Earth's magnetic dipole parameters (IGRF-13 epoch 2020.0 approximate values)
# These are approximate values - for precise work, use full IGRF model
EARTH_DIPOLE_TILT = 9.7  # degrees - tilt of dipole from rotation axis
EARTH_DIPOLE_LONGITUDE = -72.6  # degrees - geographic longitude of north pole

# Obliquity of the ecliptic at J2000 epoch
ECLIPTIC_OBLIQUITY_J2000 = 23.439291  # degrees


@dataclass
class FrameTransformResult:
    """Result of a coordinate frame transformation."""

    position: np.ndarray  # [x, y, z] in target frame (km)
    velocity: Optional[np.ndarray] = None  # [vx, vy, vz] in target frame (km/s)
    frame: str = ""  # Target frame name
    epoch: float = 0.0  # Ephemeris time of transformation


class CoordinateFrameTransformer:
    """
    Handles transformations between various coordinate frames.

    This class provides methods to transform spacecraft positions and velocities
    between different reference frames commonly used in heliophysics.
    """

    # Supported coordinate frames
    SUPPORTED_FRAMES = ["J2000", "ECLIPJ2000", "GSE", "GSM", "RTN", "HCI", "HAE"]

    def __init__(self, verbose: bool = False):
        """
        Initialize the coordinate frame transformer.

        Args:
            verbose: Whether to print debug information.
        """
        self.verbose = verbose
        self._obliquity_rad = np.radians(ECLIPTIC_OBLIQUITY_J2000)

    def _log(self, message: str) -> None:
        """Print a message if verbose mode is enabled."""
        if self.verbose:
            print(f"[CoordFrames] {message}")

    @staticmethod
    def normalize(v: np.ndarray) -> np.ndarray:
        """Normalize a vector to unit length."""
        norm = np.linalg.norm(v)
        if norm < 1e-10:
            return v
        return v / norm

    @staticmethod
    def rotation_matrix_x(angle_rad: float) -> np.ndarray:
        """Create rotation matrix for rotation about X axis."""
        c, s = np.cos(angle_rad), np.sin(angle_rad)
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

    @staticmethod
    def rotation_matrix_y(angle_rad: float) -> np.ndarray:
        """Create rotation matrix for rotation about Y axis."""
        c, s = np.cos(angle_rad), np.sin(angle_rad)
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

    @staticmethod
    def rotation_matrix_z(angle_rad: float) -> np.ndarray:
        """Create rotation matrix for rotation about Z axis."""
        c, s = np.cos(angle_rad), np.sin(angle_rad)
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

    def get_earth_position_j2000(self, et: float) -> np.ndarray:
        """Get Earth's position relative to Sun in J2000 frame."""
        state, _ = spice.spkezr("EARTH", et, "J2000", "NONE", "SUN")
        return np.array(state[:3])

    def get_earth_velocity_j2000(self, et: float) -> np.ndarray:
        """Get Earth's velocity relative to Sun in J2000 frame."""
        state, _ = spice.spkezr("EARTH", et, "J2000", "NONE", "SUN")
        return np.array(state[3:6])

    def get_sun_position_from_earth_j2000(self, et: float) -> np.ndarray:
        """Get Sun's position relative to Earth in J2000 frame."""
        state, _ = spice.spkezr("SUN", et, "J2000", "NONE", "EARTH")
        return np.array(state[:3])

    def j2000_to_eclipj2000(self, position: np.ndarray) -> np.ndarray:
        """
        Transform from J2000 equatorial to ECLIPJ2000 ecliptic coordinates.

        The transformation is a rotation about the X-axis by the obliquity angle.
        """
        rot = self.rotation_matrix_x(self._obliquity_rad)
        return rot @ position

    def eclipj2000_to_j2000(self, position: np.ndarray) -> np.ndarray:
        """Transform from ECLIPJ2000 ecliptic to J2000 equatorial coordinates."""
        rot = self.rotation_matrix_x(-self._obliquity_rad)
        return rot @ position

    def compute_gse_axes(self, et: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Compute GSE (Geocentric Solar Ecliptic) coordinate axes at given time.

        GSE coordinates:
        - Origin: Earth center
        - X: Points from Earth toward Sun
        - Z: Perpendicular to ecliptic plane (ecliptic north)
        - Y: Completes right-handed system (in ecliptic plane, duskward)

        Args:
            et: Ephemeris time

        Returns:
            Tuple of (x_axis, y_axis, z_axis) unit vectors in J2000 frame
        """
        # Get Sun position relative to Earth in J2000
        sun_from_earth = self.get_sun_position_from_earth_j2000(et)

        # X axis points toward Sun
        x_gse = self.normalize(sun_from_earth)

        # Z axis is ecliptic north pole in J2000
        # Ecliptic north pole in J2000 is [0, -sin(obl), cos(obl)]
        z_ecliptic_j2000 = np.array(
            [0.0, -np.sin(self._obliquity_rad), np.cos(self._obliquity_rad)]
        )
        z_gse = self.normalize(z_ecliptic_j2000)

        # Y completes right-handed system: Y = Z x X
        y_gse = self.normalize(np.cross(z_gse, x_gse))

        # Recompute Z to ensure orthogonality: Z = X x Y
        z_gse = self.normalize(np.cross(x_gse, y_gse))

        return x_gse, y_gse, z_gse

    def compute_gsm_axes(self, et: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Compute GSM (Geocentric Solar Magnetospheric) coordinate axes at given time.

        GSM coordinates:
        - Origin: Earth center
        - X: Points from Earth toward Sun
        - Z: Projection of magnetic dipole onto plane perpendicular to X (north)
        - Y: Completes right-handed system

        This uses a simplified dipole model. For precise work, use IGRF.

        Args:
            et: Ephemeris time

        Returns:
            Tuple of (x_axis, y_axis, z_axis) unit vectors in J2000 frame
        """
        # Get Sun position relative to Earth
        sun_from_earth = self.get_sun_position_from_earth_j2000(et)

        # X axis points toward Sun
        x_gsm = self.normalize(sun_from_earth)

        # Get Earth's rotation angle to determine dipole orientation
        # We need the orientation of Earth's magnetic dipole in J2000

        # First get the dipole axis in body-fixed (GEO) coordinates
        # The dipole is tilted from the rotation axis
        dipole_tilt_rad = np.radians(EARTH_DIPOLE_TILT)
        dipole_lon_rad = np.radians(EARTH_DIPOLE_LONGITUDE)

        # Dipole in geographic coordinates (Earth body-fixed)
        dipole_geo = np.array(
            [
                np.sin(dipole_tilt_rad) * np.cos(dipole_lon_rad),
                np.sin(dipole_tilt_rad) * np.sin(dipole_lon_rad),
                np.cos(dipole_tilt_rad),
            ]
        )

        # Transform dipole to J2000 using SPICE's transformation matrix
        try:
            # Get transformation from IAU_EARTH (body-fixed) to J2000
            rot_matrix = spice.pxform("IAU_EARTH", "J2000", et)
            dipole_j2000 = rot_matrix @ dipole_geo
        except Exception:
            # Fallback: use simple model with Earth's rotation axis
            # Earth's rotation axis in J2000 (approximately)
            dipole_j2000 = np.array([0.0, 0.0, 1.0])

        # Project dipole onto plane perpendicular to X
        # Z_gsm = dipole - (dipole . X) * X, then normalize
        dipole_proj = dipole_j2000 - np.dot(dipole_j2000, x_gsm) * x_gsm
        z_gsm = self.normalize(dipole_proj)

        # Y completes right-handed system
        y_gsm = self.normalize(np.cross(z_gsm, x_gsm))

        # Recompute Z to ensure orthogonality
        z_gsm = self.normalize(np.cross(x_gsm, y_gsm))

        return x_gsm, y_gsm, z_gsm

    def compute_rtn_axes(
        self, sc_position: np.ndarray, sc_velocity: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Compute RTN (Radial-Tangential-Normal) coordinate axes.

        RTN coordinates (spacecraft-centered, Sun-referenced):
        - R (Radial): Points from Sun toward spacecraft
        - T (Tangential): In orbital plane, perpendicular to R, in direction of motion
        - N (Normal): Completes right-handed system (perpendicular to orbital plane)

        Args:
            sc_position: Spacecraft position relative to Sun (km)
            sc_velocity: Spacecraft velocity relative to Sun (km/s)

        Returns:
            Tuple of (r_axis, t_axis, n_axis) unit vectors
        """
        # R points radially outward from Sun
        r_rtn = self.normalize(sc_position)

        # N is normal to orbital plane: N = R x V (then normalize)
        n_rtn = self.normalize(np.cross(sc_position, sc_velocity))

        # T completes right-handed system and is in orbital plane
        t_rtn = self.normalize(np.cross(n_rtn, r_rtn))

        return r_rtn, t_rtn, n_rtn

    def transform_to_gse(
        self,
        position_j2000: np.ndarray,
        et: float,
        velocity_j2000: Optional[np.ndarray] = None,
    ) -> FrameTransformResult:
        """
        Transform position (and optionally velocity) from J2000 to GSE.

        The position should be relative to Earth for meaningful GSE coordinates.

        Args:
            position_j2000: Position in J2000 frame (km), relative to Earth
            et: Ephemeris time
            velocity_j2000: Optional velocity in J2000 frame (km/s)

        Returns:
            FrameTransformResult with position in GSE frame
        """
        x_gse, y_gse, z_gse = self.compute_gse_axes(et)

        # Build transformation matrix (rows are the GSE unit vectors in J2000)
        transform = np.array([x_gse, y_gse, z_gse])

        pos_gse = transform @ position_j2000

        vel_gse = None
        if velocity_j2000 is not None:
            vel_gse = transform @ velocity_j2000

        return FrameTransformResult(
            position=pos_gse, velocity=vel_gse, frame="GSE", epoch=et
        )

    def transform_to_gsm(
        self,
        position_j2000: np.ndarray,
        et: float,
        velocity_j2000: Optional[np.ndarray] = None,
    ) -> FrameTransformResult:
        """
        Transform position (and optionally velocity) from J2000 to GSM.

        The position should be relative to Earth for meaningful GSM coordinates.

        Args:
            position_j2000: Position in J2000 frame (km), relative to Earth
            et: Ephemeris time
            velocity_j2000: Optional velocity in J2000 frame (km/s)

        Returns:
            FrameTransformResult with position in GSM frame
        """
        x_gsm, y_gsm, z_gsm = self.compute_gsm_axes(et)

        # Build transformation matrix
        transform = np.array([x_gsm, y_gsm, z_gsm])

        pos_gsm = transform @ position_j2000

        vel_gsm = None
        if velocity_j2000 is not None:
            vel_gsm = transform @ velocity_j2000

        return FrameTransformResult(
            position=pos_gsm, velocity=vel_gsm, frame="GSM", epoch=et
        )

    def transform_to_rtn(
        self,
        sc_position_sun: np.ndarray,
        sc_velocity_sun: np.ndarray,
        target_position_sun: Optional[np.ndarray] = None,
    ) -> FrameTransformResult:
        """
        Transform to RTN coordinates centered on spacecraft.

        If target_position is provided, returns that position in RTN.
        Otherwise, returns the spacecraft position in RTN (which will be [R, 0, 0]).

        Args:
            sc_position_sun: Spacecraft position relative to Sun (km)
            sc_velocity_sun: Spacecraft velocity relative to Sun (km/s)
            target_position_sun: Optional target position to transform (km)

        Returns:
            FrameTransformResult with position in RTN frame
        """
        r_rtn, t_rtn, n_rtn = self.compute_rtn_axes(sc_position_sun, sc_velocity_sun)

        # Build transformation matrix
        transform = np.array([r_rtn, t_rtn, n_rtn])

        if target_position_sun is not None:
            # Transform the target position relative to spacecraft
            relative_pos = target_position_sun - sc_position_sun
            pos_rtn = transform @ relative_pos
        else:
            # Return spacecraft position in RTN (always [R, 0, 0])
            pos_rtn = transform @ sc_position_sun

        return FrameTransformResult(position=pos_rtn, frame="RTN", epoch=0.0)

    def transform_position(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
        et: float,
        target_frame: str,
        source_frame: str = "J2000",
        observer: str = "SUN",
        earth_position: Optional[np.ndarray] = None,
    ) -> FrameTransformResult:
        """
        General transformation function to convert position to target frame.

        Args:
            position: Position vector in source frame (km)
            velocity: Velocity vector in source frame (km/s)
            et: Ephemeris time
            target_frame: Target coordinate frame
            source_frame: Source coordinate frame (default: J2000)
            observer: Observer body for source frame (default: SUN)
            earth_position: Earth position relative to observer (needed for GSE/GSM)

        Returns:
            FrameTransformResult with position in target frame
        """
        target_upper = target_frame.upper()

        if target_upper not in self.SUPPORTED_FRAMES:
            raise ValueError(
                f"Unsupported target frame: {target_frame}. "
                f"Supported: {self.SUPPORTED_FRAMES}"
            )

        # Convert source to J2000 if needed
        pos_j2000 = position
        vel_j2000 = velocity

        if source_frame.upper() == "ECLIPJ2000":
            pos_j2000 = self.eclipj2000_to_j2000(position)
            vel_j2000 = self.eclipj2000_to_j2000(velocity)

        # For standard SPICE frames, use SPICE directly
        if target_upper in ["J2000", "ECLIPJ2000"]:
            if target_upper == "ECLIPJ2000":
                pos_out = self.j2000_to_eclipj2000(pos_j2000)
                vel_out = self.j2000_to_eclipj2000(vel_j2000)
            else:
                pos_out = pos_j2000
                vel_out = vel_j2000
            return FrameTransformResult(
                position=pos_out, velocity=vel_out, frame=target_upper, epoch=et
            )

        # For GSE and GSM, need position relative to Earth
        if target_upper in ["GSE", "GSM"]:
            if observer.upper() == "SUN":
                # Get Earth position to compute spacecraft position relative to Earth
                if earth_position is None:
                    earth_pos_sun = self.get_earth_position_j2000(et)
                else:
                    earth_pos_sun = earth_position
                pos_earth = pos_j2000 - earth_pos_sun
                vel_earth = vel_j2000 - self.get_earth_velocity_j2000(et)
            elif observer.upper() == "EARTH":
                pos_earth = pos_j2000
                vel_earth = vel_j2000
            else:
                # Generic case: compute relative to Earth
                earth_state, _ = spice.spkezr("EARTH", et, "J2000", "NONE", observer)
                pos_earth = pos_j2000 - np.array(earth_state[:3])
                vel_earth = vel_j2000 - np.array(earth_state[3:6])

            if target_upper == "GSE":
                return self.transform_to_gse(pos_earth, et, vel_earth)
            else:  # GSM
                return self.transform_to_gsm(pos_earth, et, vel_earth)

        # For RTN
        if target_upper == "RTN":
            return self.transform_to_rtn(pos_j2000, vel_j2000)

        # For HCI (Heliocentric Inertial) - same as J2000 for heliocentric
        if target_upper == "HCI":
            return FrameTransformResult(
                position=pos_j2000, velocity=vel_j2000, frame="HCI", epoch=et
            )

        # For HAE (Heliocentric Aries Ecliptic) - ecliptic coordinates
        if target_upper == "HAE":
            pos_out = self.j2000_to_eclipj2000(pos_j2000)
            vel_out = self.j2000_to_eclipj2000(vel_j2000)
            return FrameTransformResult(
                position=pos_out, velocity=vel_out, frame="HAE", epoch=et
            )

        raise ValueError(f"Transformation to {target_frame} not implemented")


def get_supported_frames() -> List[str]:
    """Return list of supported coordinate frames."""
    return CoordinateFrameTransformer.SUPPORTED_FRAMES.copy()


def get_frame_description(frame: str) -> str:
    """Get a description of a coordinate frame."""
    descriptions = {
        "J2000": "Earth Mean Equator and Equinox of J2000 (inertial)",
        "ECLIPJ2000": "Ecliptic coordinates with J2000 equinox (inertial)",
        "GSE": "Geocentric Solar Ecliptic (X toward Sun, Z ecliptic north)",
        "GSM": "Geocentric Solar Magnetospheric (X toward Sun, Z toward magnetic north)",
        "RTN": "Radial-Tangential-Normal (R from Sun, T in orbital direction)",
        "HCI": "Heliocentric Inertial (same as J2000 from Sun center)",
        "HAE": "Heliocentric Aries Ecliptic (ecliptic coordinates from Sun)",
    }
    return descriptions.get(frame.upper(), f"Unknown frame: {frame}")


if __name__ == "__main__":
    print("Coordinate Frame Transformer")
    print("=" * 60)

    print("\nSupported coordinate frames:")
    for frame in get_supported_frames():
        print(f"  {frame}: {get_frame_description(frame)}")

    print("\nTo use this module:")
    print("  from coordinate_frames import CoordinateFrameTransformer")
    print("  transformer = CoordinateFrameTransformer()")
    print("  result = transformer.transform_position(pos, vel, et, 'GSE')")
