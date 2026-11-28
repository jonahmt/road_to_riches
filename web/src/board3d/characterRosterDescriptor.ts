export type PackCharacter = { assetId?: string; [key: string]: unknown };
export type PackSeat = { playerId: number; character: PackCharacter };

export function parseCharacterRosterDescriptor<T extends PackSeat = PackSeat>(descriptor: string | undefined): readonly T[] | undefined {
  if (!descriptor) return undefined;
  try {
    const value = JSON.parse(descriptor) as unknown;
    if (!Array.isArray(value) || !value.every((seat) => seat && typeof seat === "object" &&
      Number.isInteger((seat as PackSeat).playerId) && typeof (seat as PackSeat).character?.assetId === "string")) return undefined;
    return value as T[];
  } catch { return undefined; }
}

export function resolveCharacterRosterDescriptor<T extends PackSeat>(descriptor: string | undefined, generic: readonly T[]): readonly T[] {
  const parsed = parseCharacterRosterDescriptor(descriptor);
  if (!parsed) return generic;
  return parsed.map(({ playerId, character }) => ({ playerId, character: {
    modelKey: character.assetId, displayName: `Player ${playerId + 1}`, provenance: "surrogate", ...character,
  } })) as unknown as T[];
}
