/**
 * The sentiment colour each reading's label is drawn in: Pipecat Tone's nine
 * emotions, from the words, and Pipecat Voice Reader's four tones of voice,
 * two of which (neutral, sad) are emotions too.
 */
const SENTIMENT: Record<string, "warm" | "neutral" | "cold" | "hostile"> = {
  happy: "warm",
  amused: "warm",
  positive: "warm",
  neutral: "neutral",
  surprised: "neutral",
  sad: "cold",
  afraid: "cold",
  angry: "hostile",
  disgusted: "hostile",
  contemptuous: "hostile",
  frustrated: "hostile",
}

/** The sentiment token an emotion or tone of voice is drawn in. */
export function emotionColor(emotion: string): string {
  return `var(--${SENTIMENT[emotion] ?? "neutral"})`
}
