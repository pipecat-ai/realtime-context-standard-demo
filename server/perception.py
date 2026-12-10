#
# Copyright (c) 2026, Daily
#
# SPDX-License-Identifier: BSD 2-Clause License
#

"""How the caller sounded: Pipecat Tone reads their words, Pipecat Voice Reader hears their voice.

One ``PerceptionReader`` asks both about each turn and writes their signals in one
reading, at the head of the caller's message: Tone's ``emotion`` and ``sarcasm``,
then the voice's ``tone``, ``arousal``, ``laughter``, ``speech_rate`` and
``sarcasm_voice``.

The voice reader hears the caller's speech each time a VAD says they stopped, but
this pipeline has no VAD: Flux decides the turns. One in the user aggregator would
let it reopen and void turns Flux had ended, and Flux must not see its frames
either, which start an STT service's TTFB timer and hold off its reconnects. So
the reader listens on a Silero VAD of its own, as the backchannel model does
(``backchannel/flux.py``), and handles the VAD frames that VAD makes without
pushing them on.

It goes right after the STT, as a lone Tone reader would: RTVI sends the caller's
words to the client once they pass the processor after the STT that declares
perception, so anything between the two would send them unread.
"""

from typing import Any

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADAnalyzer
from pipecat.audio.vad.vad_controller import VADController
from pipecat.expressive.processors.perception_reader import PerceptionReader
from pipecat.expressive.processors.tone_reader import PipecatToneSource
from pipecat.expressive.processors.voice_reader import PipecatVoiceSource
from pipecat.frames.frames import (
    Frame,
    InputAudioRawFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessorSetup

from prefetch import TONE, VOICE


class CallerPerceptionReader(PerceptionReader):
    """Pipecat Tone and Pipecat Voice Reader, with a VAD for the voice reader alone."""

    def __init__(self, *, vad_analyzer: VADAnalyzer | None = None, **kwargs: Any):
        """Initialize the reader.

        Args:
            vad_analyzer: The VAD that tells the voice reader when the caller
                stopped speaking. Silero by default.
            **kwargs: Passed to :class:`PerceptionReader`.
        """
        super().__init__(sources=[PipecatToneSource(**TONE), PipecatVoiceSource(**VOICE)], **kwargs)
        # No idle timeout: its stop would come from a task of its own, and the
        # caller's audio never stops while the call is up, even in silence.
        self._vad_analyzer = vad_analyzer or SileroVADAnalyzer()
        self._vad = VADController(self._vad_analyzer, audio_idle_timeout=0)
        self._vad.add_event_handler("on_speech_started", self._on_speech_started)
        self._vad.add_event_handler("on_speech_stopped", self._on_speech_stopped)
        # The VAD frames made here, which stop here once the reader has them.
        self._own_vad_frames: set[int] = set()

    async def setup(self, setup: FrameProcessorSetup):
        """Set up the reader, its classifiers and its VAD."""
        await super().setup(setup)
        await self._vad.setup(setup)

    async def cleanup(self):
        """Clean up the reader, its classifiers and its VAD."""
        await super().cleanup()
        await self._vad.cleanup()

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        """Read the caller's turns, and listen for where their speech stops."""
        await super().process_frame(frame, direction)
        # After the reader has kept the audio, so a stop it hears here closes
        # speech that includes this chunk.
        if isinstance(frame, InputAudioRawFrame):
            await self._vad.process_frame(frame)

    async def push_frame(self, frame: Frame, direction: FrameDirection = FrameDirection.DOWNSTREAM):
        """Push a frame on, unless it's one of this reader's own VAD frames."""
        if frame.id in self._own_vad_frames:
            self._own_vad_frames.discard(frame.id)
            return
        await super().push_frame(frame, direction)

    async def _on_speech_started(self, controller: VADController):
        start_secs = self._vad_analyzer.params.start_secs
        await self._hear(VADUserStartedSpeakingFrame(start_secs=start_secs))

    async def _on_speech_stopped(self, controller: VADController):
        stop_secs = self._vad_analyzer.params.stop_secs
        await self._hear(VADUserStoppedSpeakingFrame(stop_secs=stop_secs))

    async def _hear(self, frame: VADUserStartedSpeakingFrame | VADUserStoppedSpeakingFrame):
        """Hand the reader a VAD frame as if one had come down the pipeline."""
        self._own_vad_frames.add(frame.id)
        await super().process_frame(frame, FrameDirection.DOWNSTREAM)
