import cv2
import numpy as np
from cvzone.HandTrackingModule import HandDetector
from som_teremim import SomTeremim


class Teremim:
    #Nomes das notas
    NOTAS_PT = ["Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si"]

    # Classes de altura (MIDI % 12) de cada modo com notas travadas
    ESCALAS = {
        "escala": {0, 2, 4, 7, 9},          
        "blues":  {4, 7, 9, 10, 11, 2},     
        "cromatica": set(range(12)),        
        "diatonica": {4, 6, 8, 9, 11, 1, 3},  
    }

    def __init__(self, config, modo="livre", modo_calibracao=False):
        # self.config = config

        
        self.modo = modo

        # --- Extração das configurações ---
        self.camera_id   = config.get("camera", 0)
        self.som_id      = config.get("som", 1)
        self.largura     = config.get("largura", 1920)
        self.altura      = config.get("altura", 1080)
        self.tela_cheia  = config.get("tela_cheia", 1)

        self.modo_calibracao = modo_calibracao

        # --- Constantes visuais ---
        self.nome_janela      = "Teremim Virtual"
        self.FONTE_TEXTO      = cv2.FONT_HERSHEY_SIMPLEX
        self.COR_TEXTO        = (0, 0, 200)     # vermelho (BGR): todos os textos
        self.COR_MAO          = (255, 0, 255)
        self.NOME_MAO         = {"Left": "Esquerda", "Right": "Direita"}

        # --- Detector de mãos ---
        self.detector = HandDetector(detectionCon=0.8, maxHands=2)

        # --- Parâmetros de calibração da mão ---
        self.escala_mao_longe = config.get("escala_mao_longe", 0.05)
        self.escala_mao_prox  = config.get("escala_mao_prox", 0.14)

        # --- Amplitude máxima enviada ao áudio (equivale a 100% na tela) ---
        self.volume_limite = 0.8

        # --- Parâmetros de frequência (semitons) ---
        self.f0           = 130.81
        self.num_semitons = 48

        # --- Modos com escala (200 Hz a 2000 Hz), afinação La4 = 440 Hz ---
        self.LA4             = 440.0
        self.freq_min_escala = 200.0
        self.freq_max_escala = 2000.0
        self.quantizado      = modo in self.ESCALAS
        self.notas_escala    = self._gerar_escala(self.ESCALAS.get(modo, self.ESCALAS["escala"]))

        # --- Suavização enviada ao áudio ---
        self.freq_suave = 440.0

        # --- Layout (calculado também em iniciar() com o tamanho real do frame) ---
        self._calcular_layout()

        # --- Objetos que serão inicializados no iniciar() ---
        self.video = None
        self.audio = None

    # ------------------------------------------------------------------
    # Métodos privados (lógica interna)
    # ------------------------------------------------------------------
    def _calcular_layout(self):
        #Posições e tamanhos proporcionais a self.largura / self.altura.#
        self.metade_largura = self.largura // 2

        # Fonte proporcional à altura (referência 1080p), com piso para ficar legível
        fator = max(self.altura / 1080, 0.6)
        self.ESCALA_TEXTO    = 0.7 * fator
        self.ESPESSURA_TEXTO = max(1, round(2 * fator))

        # Informações principais (volume e frequência) maiores
        self.ESCALA_INFO    = 1.4 * fator
        self.ESPESSURA_INFO = max(2, round(3 * fator))

        # Nota com destaque: grande, abaixo da frequência, com fundo
        self.ESCALA_NOTA    = 2.5 * fator
        self.ESPESSURA_NOTA = max(3, round(6 * fator))
        self.COR_NOTA       = self.COR_TEXTO
        self.COR_FUNDO_NOTA = (255, 255, 255)    # branco
        self.margem         = int(self.largura * 0.0104)

        self.pos_volume = (self.margem, int(self.altura * 0.05))
        # Frequência e Escala norm: alinhadas à direita (x calculado pelo tamanho do texto)
        self.y_freq     = int(self.altura * 0.05)
        # Nota: caixa começa logo abaixo da frequência
        (_, h_nota), base_nota = cv2.getTextSize("Sol#4", self.FONTE_TEXTO,
                                                 self.ESCALA_NOTA, self.ESPESSURA_NOTA)
        pad_nota    = int(h_nota * 0.35)
        topo_caixa  = int(self.altura * 0.075)
        self.y_nota = topo_caixa + pad_nota + h_nota   # linha de base da nota
        # Escala norm (calibração): abaixo da caixa da nota
        fundo_caixa   = self.y_nota + base_nota + pad_nota
        self.y_escala = fundo_caixa + int(self.altura * 0.035)

        # Linhas guia de volume
        self.comprimento_linha_volume = int(self.largura * 0.03)
        self.volume_max = int(self.altura * 0.08)
        self.volume_min = int(self.altura * 0.8)

    def _desenhar_maos(self, frame, maos):
        #Desenha landmarks, caixa e nome (em português) de cada mão.
        landmarks = self.detector.results.multi_hand_landmarks or []
        for mao, hand_lms in zip(maos, landmarks):
            self.detector.mpDraw.draw_landmarks(
                frame, hand_lms, self.detector.mpHands.HAND_CONNECTIONS
            )
            x, y, w, h = mao["bbox"]
            cv2.rectangle(frame, (x - 20, y - 20), (x + w + 20, y + h + 20),
                          self.COR_MAO, 2)
            cv2.putText(frame, self.NOME_MAO[mao["type"]], (x - 30, y - 30),
                        cv2.FONT_HERSHEY_PLAIN, 4, self.COR_MAO, 2)

    def _texto_direita(self, frame, texto, y, escala, espessura, cor):
        #Escreve o texto alinhado à margem direita do frame.
        (w, _), _ = cv2.getTextSize(texto, self.FONTE_TEXTO, escala, espessura)
        x = self.largura - self.margem - w
        cv2.putText(frame, texto, (x, y), self.FONTE_TEXTO, escala, cor, espessura)

    def _desenhar_nota(self, frame, texto):
        #Nota em destaque: abaixo da frequência (alinhada à direita), sobre fundo semitransparente.
        (w, h), base = cv2.getTextSize(texto, self.FONTE_TEXTO,
                                       self.ESCALA_NOTA, self.ESPESSURA_NOTA)
        pad = int(h * 0.35)
        x = self.largura - self.margem - pad - w
        y = self.y_nota

        x1, y1 = max(0, x - pad), max(0, y - h - pad)
        x2, y2 = min(self.largura, x + w + pad), min(self.altura, y + base + pad)

        # Fundo semitransparente só na região da caixa
        roi = frame[y1:y2, x1:x2]
        fundo = np.full_like(roi, self.COR_FUNDO_NOTA)
        cv2.addWeighted(fundo, 0.7, roi, 0.3, 0, dst=roi)
        cv2.rectangle(frame, (x1, y1), (x2, y2), self.COR_NOTA, max(2, self.ESPESSURA_NOTA // 2))

        cv2.putText(frame, texto, (x, y), self.FONTE_TEXTO,
                    self.ESCALA_NOTA, self.COR_NOTA, self.ESPESSURA_NOTA)

    def _configurar_video(self):
        video = cv2.VideoCapture(self.camera_id)
        video.set(3, self.largura)   # largura
        video.set(4, self.altura)    # altura

        if self.tela_cheia == 1:
            cv2.namedWindow(self.nome_janela, cv2.WINDOW_NORMAL)
            cv2.setWindowProperty(
                self.nome_janela,
                cv2.WND_PROP_FULLSCREEN,
                cv2.WINDOW_FULLSCREEN
            )
        return video

    # def _normaliza_landmarks(self, lmList):
    #     pulso_x, pulso_y = lmList[0][0], lmList[0][1]
    #     rel = [(i[0] - pulso_x, i[1] - pulso_y) for i in lmList]
    #     max_val = max(max(abs(x), abs(y)) for x, y in rel)
    #     if max_val == 0:
    #         return rel
    #     return [(x / max_val, y / max_val) for x, y in rel]

    def _escala_mao(self, lmList):
        p5 = np.array(lmList[5][:2],  dtype=float)
        p17 = np.array(lmList[17][:2], dtype=float)
        return float(np.linalg.norm(p5 - p17))

    def _distancia_para_frequencia(self, dist_norm, escala_min, escala_max,f0=55.0, num_semitons=48, quantizar=False):
        S = np.interp(dist_norm, [escala_min, escala_max], [0, num_semitons])
        S = float(np.clip(S, 0, num_semitons))
        if quantizar:
            S = round(S)
        return f0 * (2 ** (S / 12))

    def _gerar_escala(self, classes):
        #Notas MIDI cujas classes de altura estão em `classes`, entre freq_min e freq_max.
        midi_min = int(np.ceil(69 + 12 * np.log2(self.freq_min_escala / self.LA4)))
        midi_max = int(np.floor(69 + 12 * np.log2(self.freq_max_escala / self.LA4)))
        return [m for m in range(midi_min, midi_max + 1) if m % 12 in classes]

    def _midi_para_frequencia(self, midi):
        return self.LA4 * 2 ** ((midi - 69) / 12)

    def _nome_nota(self, midi):
        oitava = midi // 12 - 1
        return f"{self.NOTAS_PT[midi % 12]}{oitava}"

    def _distancia_para_nota_escala(self, dist_norm):
        #Mapeia a escala da mão para uma nota MIDI da escala do modo atual.
        indice = np.interp(dist_norm,
                           [self.escala_mao_longe, self.escala_mao_prox],
                           [0, len(self.notas_escala) - 1])
        return self.notas_escala[int(round(indice))]

    # ------------------------------------------------------------------
    # Método público principal
    # ------------------------------------------------------------------
    def iniciar(self):
        self.video = self._configurar_video()

        # A câmera pode entregar resolução diferente da pedida: usa a real
        ok, frame = self.video.read()
        if ok and frame is not None:
            self.altura, self.largura = frame.shape[:2]
            self._calcular_layout()

        self.audio = SomTeremim(self.som_id, tamanho_bloco=2048)
        self.audio.start()

        try:
            while True:
                ok, frame = self.video.read()
                if not ok or frame is None:
                    continue

                frame = cv2.flip(frame, 1)
                maos, frame = self.detector.findHands(frame, draw=False, flipType=False)
                self._desenhar_maos(frame, maos)

                # --- Linhas guia de volume ---
                cv2.line(frame,
                         (0, self.volume_max),
                         (self.comprimento_linha_volume, self.volume_max),
                         self.COR_TEXTO, self.ESPESSURA_TEXTO)
                cv2.putText(frame, "Volume Maximo",
                            (self.comprimento_linha_volume + 5, self.volume_max + 5),
                            self.FONTE_TEXTO, self.ESCALA_TEXTO,
                            self.COR_TEXTO, self.ESPESSURA_TEXTO)

                cv2.line(frame,
                         (0, self.volume_min),
                         (self.comprimento_linha_volume, self.volume_min),
                         self.COR_TEXTO, self.ESPESSURA_TEXTO)
                cv2.putText(frame, "Volume Minimo",
                            (self.comprimento_linha_volume + 5, self.volume_min + 5),
                            self.FONTE_TEXTO, self.ESCALA_TEXTO,
                            self.COR_TEXTO, self.ESPESSURA_TEXTO)

                volume_temp = 0.0
                frequencia_temp = self.audio.freq_alvo
                mao_direita = False   # sem mão direita (frequência) não há som

                if maos:
                    for mao in maos:
                        tipo_mao = mao["type"]
                        centro_x_mao = mao["center"][0]
                        lmList = mao["lmList"]

                        # ----- MÃO ESQUERDA VOLUME -----
                        if centro_x_mao < self.metade_largura and tipo_mao == "Left":
                            eixo_y = mao["center"][1] / self.altura
                            y1_norm = self.volume_max / self.altura
                            y2_norm = self.volume_min / self.altura

                            volume_temp = float(
                                np.interp(eixo_y, [y1_norm, y2_norm], [self.volume_limite, 0.0])
                            )
                            volume_temp = float(np.clip(volume_temp, 0.0, self.volume_limite))

                            cv2.putText(
                                frame,
                                f'Volume: {round(volume_temp / self.volume_limite * 100)}%',
                                self.pos_volume,
                                self.FONTE_TEXTO, self.ESCALA_INFO,
                                self.COR_TEXTO, self.ESPESSURA_INFO
                            )

                        # ----- MÃO DIREITA FREQUÊNCIA -----
                        if tipo_mao == "Right":
                            mao_direita = True
                            dist_norm = self._escala_mao(lmList) / self.largura
                            if self.quantizado:
                                nota = self._distancia_para_nota_escala(dist_norm)
                                frequencia_temp = self._midi_para_frequencia(nota)
                            else:
                                frequencia_temp = self._distancia_para_frequencia(
                                    dist_norm,
                                    self.escala_mao_longe,
                                    self.escala_mao_prox,
                                    f0=self.f0,
                                    num_semitons=self.num_semitons,
                                    quantizar=False   # True = notas travadas
                                )

                            self._texto_direita(
                                frame,
                                f'Freq: {frequencia_temp:.2f} Hz',
                                self.y_freq,
                                self.ESCALA_INFO, self.ESPESSURA_INFO,
                                self.COR_TEXTO
                            )
                            if self.quantizado:
                                self._desenhar_nota(frame, self._nome_nota(nota))
                            if self.modo_calibracao:
                                self._texto_direita(
                                    frame,
                                    f'Escala norm: {dist_norm:.4f}',
                                    self.y_escala,
                                    self.ESCALA_TEXTO, self.ESPESSURA_TEXTO,
                                    self.COR_TEXTO
                                )

                if mao_direita:
                    alpha = 0.2  # Ajuste entre 0.05 (muito suave/lento) e 0.3 (rápido/sensível)
                    if self.quantizado:
                        # Nota exata da escala, sem deslizar entre notas
                        self.freq_suave = frequencia_temp
                    else:
                        self.freq_suave += alpha * (frequencia_temp - self.freq_suave)

                    # Volume vai direto: a suavização é feita no callback de áudio
                    self.audio.set_parametros(self.freq_suave, volume_temp)
                else:
                    # Silencia mantendo a última frequência (evita "deslizar" a partir de 0 Hz)
                    self.audio.set_parametros(self.freq_suave, 0.0)

                cv2.imshow(self.nome_janela, frame)

                if cv2.waitKey(1) == 27:          # ESC
                    break

        finally:
            self.audio.stop()
            self.video.release()
            cv2.destroyAllWindows()
