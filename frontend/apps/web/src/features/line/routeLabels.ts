/** Generous width of one character, as a share of the font size, so a label never ends up cut. */
const CHARACTER_WIDTH = 0.62;

export const textWidth = (text: string, fontSize: number) => text.length * fontSize * CHARACTER_WIDTH;

/** One line if it fits in the room; if not, two lines as even as the words allow. */
export function wrapLabel(text: string, room: number, fontSize: number): string[] {
  const words = text.split(" ");
  if (words.length < 2 || textWidth(text, fontSize) <= room) return [text];
  const splits = words.slice(1).map((_, index) => [
    words.slice(0, index + 1).join(" "),
    words.slice(index + 1).join(" "),
  ]);
  const longest = (lines: string[]) => Math.max(...lines.map((line) => line.length));
  return splits.reduce((best, lines) => (longest(lines) < longest(best) ? lines : best));
}
