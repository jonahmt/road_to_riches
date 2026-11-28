import type { CSSProperties } from "react";

type Glyph = {
  page: number;
  x: number;
  y: number;
  left: number;
  width: number;
  advance: number;
};
type FontManifest = {
  glyphCell: { width: number; height: number; baseline: number };
  sheet: { width: number; height: number };
  glyphs: Record<string, Glyph>;
  pages: string[];
};
type UiManifest = { fonts?: Record<string, FontManifest> };

const manifestModules = import.meta.glob<string>(
  "../../.runtime/fortune-street-ui-native/manifest.json",
  { query: "?raw", import: "default", eager: true },
);
const sheetModules = import.meta.glob<string>(
  "../../.runtime/fortune-street-ui-native/fonts/*.png",
  { query: "?url", import: "default", eager: true },
);
const uiManifest = JSON.parse(
  Object.values(manifestModules)[0] ?? "{}",
) as UiManifest;
const sheetUrls = Object.fromEntries(
  Object.entries(sheetModules).map(([path, url]) => [path.split("/").pop(), url]),
);

export function NativeBitmapText({
  text,
  className,
  size = 14,
  numeric = false,
  referenceHeight,
  preserveInk = false,
}: {
  text: string;
  className?: string;
  size?: number;
  numeric?: boolean;
  referenceHeight?: number;
  preserveInk?: boolean;
}) {
  const characters = [...text];
  const numberFont = uiManifest.fonts?.["font_alps_number.brfna"];
  const mainFont = uiManifest.fonts?.["font_IWAp_shinGothic.brfna"];
  const candidates = numeric ? [numberFont, mainFont] : [mainFont];
  const font = candidates.find((candidate) =>
    candidate && characters.every((char) => candidate.glyphs[char] !== undefined),
  );
  const glyphs = characters.map((char) => font?.glyphs[char]);
  const canRender = Boolean(font && glyphs.length && glyphs.every(Boolean));
  const unit = referenceHeight ? "vh" : "px";
  const cellHeight = referenceHeight ? referenceHeight * 100 / 448 : size * 1.7;
  const scale = font ? cellHeight / font.glyphCell.height : 1;

  return (
    <span className={className}>
      <span className="native-bitmap-sr-only">{text}</span>
      <span className="native-bitmap-run" aria-hidden="true">
        {canRender
          ? glyphs.map((glyph, index) => {
              const entry = glyph!;
              const page = font!.pages[entry.page];
              const pageName = page?.split("/").pop();
              const url = pageName ? sheetUrls[pageName] : undefined;
              if (!url) return <span key={`${index}-${text[index]}`}>{text[index]}</span>;
              const position = `${-(entry.x * scale)}${unit} ${-(entry.y * scale)}${unit}`;
              const glyphStyle: CSSProperties = {
                display: "inline-block",
                width: `${Math.max(0, entry.width * scale)}${unit}`,
                height: `${font!.glyphCell.height * scale}${unit}`,
                marginInlineStart: `${entry.left * scale}${unit}`,
                marginInlineEnd: `${(entry.advance - entry.left - entry.width) * scale}${unit}`,
                verticalAlign: `${(font!.glyphCell.height - font!.glyphCell.baseline) * scale}${unit}`,
                backgroundColor: "currentColor",
                ...(preserveInk ? {
                  backgroundImage: `url("${url}")`,
                  backgroundBlendMode: "multiply",
                  backgroundPosition: position,
                  backgroundRepeat: "no-repeat",
                  backgroundSize: `${font!.sheet.width * scale}${unit} ${font!.sheet.height * scale}${unit}`,
                } : {}),
                WebkitMaskImage: `url("${url}")`,
                maskImage: `url("${url}")`,
                WebkitMaskRepeat: "no-repeat",
                maskRepeat: "no-repeat",
                WebkitMaskPosition: position,
                maskPosition: position,
                WebkitMaskSize: `${font!.sheet.width * scale}${unit} ${font!.sheet.height * scale}${unit}`,
                maskSize: `${font!.sheet.width * scale}${unit} ${font!.sheet.height * scale}${unit}`,
              };
              return <span key={`${index}-${text[index]}`} style={glyphStyle} />;
            })
          : text}
      </span>
    </span>
  );
}
