import sounddevice as sd
import numpy as np


class SomTeremim:
    def __init__(self, id_dispositivo, sample_rate=44100, tamanho_bloco=512):
        self.tamanho_bloco = tamanho_bloco
        self.sample_rate = sample_rate
        self.id_dispositivo = id_dispositivo

        self.freq_alvo = 440.0
        self.vol_alvo = 0.0
        self.freq_atual = 440.0
        self.vol_atual = 0.0
        self.fase_acumulada = 0.0

        # Suavização do volume por amostra (constante de tempo em segundos)
        # e limiar abaixo do qual o volume é cortado para zero
        self.tau_vol = 0.04
        self.limiar_silencio = 0.005

        self.stream = sd.OutputStream(
            device=self.id_dispositivo,
            channels=1,
            callback=self.callback,
            samplerate=self.sample_rate,
            blocksize=self.tamanho_bloco,
            dtype='float32'
        )

    def callback(self, outdata, frames, time_info, status):
        fator_freq = 0.8

        freqs = np.linspace(
            self.freq_atual,
            self.freq_atual + (self.freq_alvo - self.freq_atual) * fator_freq,
            frames
        )

        # Atualiza para o próximo bloco ultimo valor do bloco
        self.freq_atual = freqs[-1]

        # Volume: aproximação exponencial ao alvo, calculada amostra a amostra
        a = np.exp(-1.0 / (self.sample_rate * self.tau_vol))
        vols = self.vol_alvo + (self.vol_atual - self.vol_alvo) * a ** np.arange(1, frames + 1)
        if self.vol_alvo == 0.0:
            vols[vols < self.limiar_silencio] = 0.0
        self.vol_atual = float(vols[-1])

        # Isso é o que impede o som de "pular" ou "rasgar" no grave/agudo
        deltas_fase = 2 * np.pi * freqs / self.sample_rate
        fases = self.fase_acumulada + np.cumsum(deltas_fase)

        onda = vols * np.sin(fases)
        # outdata [:,0] manda todas os 512 blocos como mono
        outdata[:, 0] = onda.astype(np.float32)

        self.fase_acumulada = fases[-1] % (2 * np.pi)

    def start(self):
        self.stream.start()

    def stop(self):
        self.stream.stop()
        self.stream.close()

    def set_parametros(self, frequencia, volume):
        self.freq_alvo = frequencia
        self.vol_alvo = volume
