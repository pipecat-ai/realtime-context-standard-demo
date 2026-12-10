import type { UserPerceptionSignal } from "@pipecat-ai/client-js"

import { Segments } from "@/components/meters"
import { emotionColor } from "@/lib/sentiment"

/**
 * How a user line was read, as labelled pairs in the same order on every
 * line. First the words, from Pipecat Tone: the likeliest emotion in its
 * sentiment colour with its confidence, then the chance the line is sarcastic.
 * Then the voice, from Pipecat Voice Reader: its likeliest tone, coloured the
 * same way, the chance the delivery alone sounds sarcastic, and the chance the
 * user laughed. A row shows only once its reader has read the line.
 */
export function Readings({
  perception,
}: {
  perception: UserPerceptionSignal[]
}) {
  const signal = (name: string) => perception.find((s) => s.name === name)
  const emotion = signal("emotion")?.labels[0]
  const sarcasm = signal("sarcasm")?.value
  const tone = signal("tone")?.labels[0]
  const sarcasmVoice = signal("sarcasm_voice")?.value
  const laughter = signal("laughter")?.value

  return (
    <>
      {(emotion !== undefined || sarcasm !== undefined) && (
        <p className="readout-readings">
          {emotion && <Label name="emotion" {...emotion} />}
          {sarcasm !== undefined && (
            <Value name="sarcasm" value={sarcasm} color="var(--sarcasm)" />
          )}
        </p>
      )}
      {(tone !== undefined ||
        sarcasmVoice !== undefined ||
        laughter !== undefined) && (
        <p className="readout-readings">
          {tone && <Label name="voice" {...tone} />}
          {sarcasmVoice !== undefined && (
            <Value
              name="voice sarcasm"
              value={sarcasmVoice}
              color="var(--sarcasm)"
            />
          )}
          {laughter !== undefined && (
            <Value name="laughter" value={laughter} color="var(--warm)" />
          )}
        </p>
      )}
    </>
  )
}

/** A signal read as labels: its likeliest, in its sentiment colour. */
function Label({
  name,
  label,
  confidence,
}: {
  name: string
  label: string
  confidence: number
}) {
  const color = emotionColor(label)
  return (
    <span className="readout-reading">
      <b>{name}</b>
      <span style={{ color }}>{label}</span>
      <Segments value={confidence} color={color} />
      <small>{Math.round(confidence * 100)}%</small>
    </span>
  )
}

/** A signal read as a chance, from 0 to 1. */
function Value({
  name,
  value,
  color,
}: {
  name: string
  value: number
  color: string
}) {
  return (
    <span className="readout-reading">
      <b>{name}</b>
      <Segments value={value} color={color} />
      <small>{value.toFixed(2)}</small>
    </span>
  )
}
