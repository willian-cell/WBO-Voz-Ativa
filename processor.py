import os
import torch
import numpy as np
from faster_whisper import WhisperModel
import torchaudio
# Monkey Patch para erro de compatibilidade com versões novas do torchaudio
if not hasattr(torchaudio, 'list_audio_backends'):
    torchaudio.list_audio_backends = lambda: []

from speechbrain.inference.speaker import EncoderClassifier
from scipy.spatial.distance import cosine
import json

class VoiceProcessor:
    _instance = None
    _whisper_model = None
    _speaker_model = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(VoiceProcessor, cls).__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._load_models()

    def _load_models(self):
        """Loads models on demand or startup."""
        if self._whisper_model is None:
            # Load small model for efficiency; can be adjusted to base, medium, large-v3.
            self._whisper_model = WhisperModel("small", device=self.device, compute_type="float32")
        
        if self._speaker_model is None:
            # ECAPA-TDNN is excellent for speaker verification.
            self._speaker_model = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                run_opts={"device": self.device}
            )

    def transcribe(self, audio_path, task="transcribe", target_lang=None):
        """
        Transcribes or translates audio using Faster-Whisper.
        task: 'transcribe' or 'translate'
        """
        segments, info = self._whisper_model.transcribe(
            audio_path,
            task=task,
            language=target_lang,
            beam_size=5
        )
        
        text = " ".join([segment.text for segment in segments])
        return text.strip(), info.language

    def extract_embedding(self, audio_path):
        """
        Extracts speaker embedding from audio using SpeechBrain's ECAPA-TDNN.
        """
        signal, fs = torchaudio.load(audio_path)
        # Ensure correct sample rate (ECAPA-TDNN trained on 16kHz)
        if fs != 16000:
            resampler = torchaudio.transforms.Resample(fs, 16000)
            signal = resampler(signal)
            fs = 16000
            
        # Ensure mono
        if signal.shape[0] > 1:
            signal = torch.mean(signal, dim=0, keepdim=True)
            
        embeddings = self._speaker_model.encode_batch(signal)
        # Normalize and convert to numpy
        embedding = embeddings[0, 0].cpu().numpy().tolist()
        return embedding

    def compare_embeddings(self, emb1, emb2):
        """
        Calculates similarity between two speaker embeddings.
        Returns a score from 0 to 1 (1 being identical).
        """
        similarity = 1 - cosine(emb1, emb2)
        return float(similarity)

    def identify_speaker(self, new_embedding, known_speakers, threshold=0.25):
        """
        Finds the best match for the new embedding from a list of known speakers.
        threshold: minimum similarity required (0.25 is usually good for ECAPA-TDNN).
        """
        best_match = None
        best_score = -1
        
        for speaker in known_speakers:
            # known_speakers expected as objects with 'id', 'name', 'embedding_vector'
            similarity = self.compare_embeddings(new_embedding, speaker.embedding_vector)
            if similarity > best_score:
                best_score = similarity
                best_match = speaker
                
        if best_score >= threshold:
            return best_match, best_score
        
        return None, best_score

    async def speak(self, text, voice_type="female", lang="pt-BR", output_path="output.mp3"):
        """
        Generates high-quality TTS using edge-tts.
        voice_type: 'male' or 'female'
        lang: 'pt-BR' or 'en-US'
        """
        import edge_tts
        
        # Voice Mapping
        voices = {
            "pt-BR": {
                "female": "pt-BR-FranciscaNeural",
                "male": "pt-BR-AntonioNeural"
            },
            "en-US": {
                "female": "en-US-AvaNeural",
                "male": "en-US-AndrewNeural"
            }
        }
        
        selected_voice = voices.get(lang, voices["pt-BR"]).get(voice_type, "pt-BR-FranciscaNeural")
        
        communicate = edge_tts.Communicate(text, selected_voice)
        await communicate.save(output_path)
        return output_path
