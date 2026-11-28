export interface CannonTargetOption {
  playerId: number;
  position: number;
  label: string;
}

export function cannonTargetOptions(value: unknown): CannonTargetOption[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((target) => {
    if (typeof target !== "object" || target === null || Array.isArray(target)) return [];
    const record = target as Record<string, unknown>;
    const playerId = Number(record.player_id);
    const position = Number(record.position);
    if (!Number.isInteger(playerId) || !Number.isInteger(position)) return [];
    return [{ playerId, position, label: `Player ${playerId + 1} · Square #${position}` }];
  });
}
