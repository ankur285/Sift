// Splits an Ask answer's light Markdown into blocks: paragraphs and "- " bullet lists.
// Claude only uses these (the prompt asks for sentences or a short bullet list).

export type AnswerBlock = { kind: "p" | "ul"; lines: string[] };

export function parseAnswer(text: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    const bullet = line.match(/^[-*•]\s+(.*)$/);
    const last = blocks[blocks.length - 1];
    if (!line) blocks.push({ kind: "p", lines: [] }); // a blank line ends the block
    else if (bullet) {
      if (last?.kind === "ul") last.lines.push(bullet[1]);
      else blocks.push({ kind: "ul", lines: [bullet[1]] });
    } else if (last?.kind === "p") last.lines.push(line);
    else blocks.push({ kind: "p", lines: [line] });
  }
  return blocks.filter((b) => b.lines.length > 0);
}
