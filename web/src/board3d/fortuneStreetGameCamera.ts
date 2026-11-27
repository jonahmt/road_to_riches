import type { Point3 } from "./geometry";

/** DOL-backed normal gameplay camera parameter sets from GameBcamera. */
export const FORTUNE_STREET_GAME_CAMERA = {
  avatar: {
    modeId: 1,
    eyeDistanceNative: 82,
    elevationDegrees: 58,
    imageUpOffsetNative: -0.4,
    retentionCoefficient: 0.85,
  },
  dice: {
    modeId: 5,
    eyeDistanceNative: 67,
    elevationDegrees: 36,
    imageUpOffsetNative: 10.5,
    retentionCoefficient: 0.97,
  },
} as const;

export type FortuneStreetGameCameraMode = keyof typeof FORTUNE_STREET_GAME_CAMERA;

/**
 * Source-calibrated camera scale: GameTileMap::CalcTilePos maps a 64-unit FRB
 * tile through 10 * (1/64) = 10 native units; convert_frb.py maps that same
 * FRB interval to 64/16 = 4 web units. Thus 4/10 web units per native unit.
 */
export const FORTUNE_STREET_BOARD_UNITS_PER_NATIVE_UNIT = 4 / 10;

const VERTICAL_FOV_DEGREES = 35;
const NEAR_NATIVE_UNITS = 10;
const FAR_NATIVE_UNITS = 3500;

export interface FortuneStreetCameraProjection {
  fovDegrees: number;
  near: number;
  far: number;
}

export interface FortuneStreetGameCameraPose {
  /** Camera position relative to the board's camera target. */
  eye: Point3;
  /** Look-at point; includes the source camera's image-up adjustment. */
  target: Point3;
  projection: FortuneStreetCameraProjection;
  retentionCoefficient: number;
}

/**
 * Return the native game's normal avatar/dice camera pose in board units.
 *
 * `worldUnitsPerNativeUnit` is 0.4 for the current web board. Pass 1 when a
 * preview is expressed in the game's native 3D units. `yawRadians` is the
 * source board/tile yaw (not the avatar's visual facing angle); axis-aligned
 * planar boards use zero until authored tile rotations are available.
 */
export function fortuneStreetGameCameraPose(
  mode: FortuneStreetGameCameraMode,
  focus: Point3,
  yawRadians = 0,
  worldUnitsPerNativeUnit = FORTUNE_STREET_BOARD_UNITS_PER_NATIVE_UNIT,
): FortuneStreetGameCameraPose {
  if (!Number.isFinite(yawRadians)) throw new RangeError("camera yaw must be finite");
  if (!Number.isFinite(worldUnitsPerNativeUnit) || worldUnitsPerNativeUnit <= 0) {
    throw new RangeError("camera unit scale must be positive and finite");
  }

  const parameters = FORTUNE_STREET_GAME_CAMERA[mode];
  const elevation = parameters.elevationDegrees * Math.PI / 180;
  const sinElevation = Math.sin(elevation);
  const cosElevation = Math.cos(elevation);
  const sinYaw = Math.sin(yawRadians);
  const cosYaw = Math.cos(yawRadians);
  const radius = parameters.eyeDistanceNative * worldUnitsPerNativeUnit;

  // GameBcamera rotates its default (0, radius*sin(elevation),
  // radius*cos(elevation)) eye vector around world Y by the board yaw.
  const radial: Point3 = [
    radius * cosElevation * sinYaw,
    radius * sinElevation,
    radius * cosElevation * cosYaw,
  ];
  // Camera-up is the world +Y vector projected onto the camera image plane.
  const imageUp: Point3 = [
    -sinElevation * sinYaw,
    cosElevation,
    -sinElevation * cosYaw,
  ];
  const upOffset = parameters.imageUpOffsetNative * worldUnitsPerNativeUnit;
  const adjustedTarget: Point3 = [
    focus[0] + imageUp[0] * upOffset,
    focus[1] + imageUp[1] * upOffset,
    focus[2] + imageUp[2] * upOffset,
  ];

  return {
    eye: [adjustedTarget[0] + radial[0], adjustedTarget[1] + radial[1], adjustedTarget[2] + radial[2]],
    target: adjustedTarget,
    projection: fortuneStreetGameCameraProjection(worldUnitsPerNativeUnit),
    retentionCoefficient: parameters.retentionCoefficient,
  };
}

export function fortuneStreetGameCameraProjection(
  worldUnitsPerNativeUnit = FORTUNE_STREET_BOARD_UNITS_PER_NATIVE_UNIT,
): FortuneStreetCameraProjection {
  if (!Number.isFinite(worldUnitsPerNativeUnit) || worldUnitsPerNativeUnit <= 0) {
    throw new RangeError("camera unit scale must be positive and finite");
  }
  return {
    fovDegrees: VERTICAL_FOV_DEGREES,
    near: NEAR_NATIVE_UNITS * worldUnitsPerNativeUnit,
    far: FAR_NATIVE_UNITS * worldUnitsPerNativeUnit,
  };
}

/** Convert the source coefficient to a per-frame interpolation amount. */
export function fortuneStreetGameCameraBlend(
  mode: FortuneStreetGameCameraMode,
  elapsedSeconds: number,
  snap = false,
): number {
  if (snap) return 1;
  const elapsed = Math.max(0, Number.isFinite(elapsedSeconds) ? elapsedSeconds : 0);
  return 1 - Math.pow(FORTUNE_STREET_GAME_CAMERA[mode].retentionCoefficient, elapsed * 30);
}
