import subprocess
import sys
from teremim import Teremim


class MenuTeremim:
    def __init__(self):
        self.config_padrao = {
            "camera": 0,
            "som": 1,
            "largura": 1920,
            "altura": 1080,
            "tela_cheia": 1,
            "escala_mao_longe": 0.04,
            "escala_mao_prox": 0.15
        }

    def limpar_tela(self):
        subprocess.run(['clear'])

    def sair(self):
        print("\nEncerrando o Teremim Virtual.\n")
        sys.exit()

    def checar_dispositivo_audio(self):
        import sounddevice as sd
        dispositivos = sd.query_devices()
        print("### Checando dispositivos de Audio ###\n")
        for i, nome in enumerate(dispositivos):
            if nome['max_output_channels'] > 0:
                print(f'ID do dispositivo {nome["name"]} = {i}')
        input("\nPressione qualquer tecla para continuar...")

    def configurar_audio(self):
        while True:
            self.limpar_tela()
            print("=" * 50)
            print("          CONFIGURACOES DE AUDIO           ")
            print("1 - Conferir dispositivos de audio")
            print("2 - Configurar ID de audio")
            print("3 - Voltar")
            print("99 - Sair")
            print("=" * 50)
            opcao = input(">> Escolha uma opcao: ").strip()

            if opcao == "1":
                self.limpar_tela()
                self.checar_dispositivo_audio()
            elif opcao == "2":
                try:
                    self.config_padrao["som"] = int(
                        input("\nDigite o ID do dispositivo de audio: ")
                    )
                except ValueError:
                    input("\n[ERRO] Digite um numero! Enter...")
            elif opcao == "3":
                break
            elif opcao == "99":
                self.sair()
            else:
                input("\nOpcao invalida! Pressione Enter...")

    def configurar_resolucao(self):
        while True:
            self.limpar_tela()
            print("=" * 50)
            print("          CONFIGURACOES DE RESOLUCAO           ")
            print("1 - Ativar/Desativar tela cheia")
            print("2 - Configurar Largura")
            print("3 - Configurar Altura")
            print("4 - Voltar")
            print("99 - Sair")
            print("=" * 50)
            opcao = input(">> Escolha uma opcao: ").strip()

            if opcao == "1":
                v = input("\nTela cheia? 1 - Sim | 0 - Nao: ").strip()
                if v in ["0", "1"]:
                    self.config_padrao["tela_cheia"] = int(v)
            elif opcao == "2":
                try:
                    self.config_padrao["largura"] = int(
                        input("\nDigite a largura da tela: ")
                    )
                except ValueError:
                    input("\n[ERRO] Digite um numero! Enter...")
            elif opcao == "3":
                try:
                    self.config_padrao["altura"] = int(
                        input("\nDigite a altura da tela: ")
                    )
                except ValueError:
                    input("\n[ERRO] Digite um numero! Enter...")
            elif opcao == "4":
                break
            elif opcao == "99":
                self.sair()
            else:
                input("\nOpcao invalida! Pressione Enter...")

    def configurar_calibracao(self):
        while True:
            self.limpar_tela()
            print("=" * 50)
            print("          CALIBRAR DISTANCIA           ")
            print(f"1 - Escala mao longe (nota mais grave) | [ {self.config_padrao['escala_mao_longe']} ]")
            print(f"2 - Escala mao proxima (nota mais aguda) | [ {self.config_padrao['escala_mao_prox']} ]")
            print("3 - Testar valores")
            print("4 - Voltar")
            print("99 - Sair")
            print("=" * 50)
            opcao = input(">> Escolha uma opcao: ").strip()

            if opcao == "3":
                self.limpar_tela()
                app = Teremim(self.config_padrao, modo_calibracao=True)
                app.iniciar()   # type: ignore
            elif opcao in ("1", "2"):
                chave = "escala_mao_longe" if opcao == "1" else "escala_mao_prox"
                try:
                    valor = float(
                        input("\nDigite o novo valor (ex: 0.04): ").replace(",", ".")
                    )
                except ValueError:
                    input("\n[ERRO] Digite um numero! Enter...")
                    continue
                longe = valor if opcao == "1" else self.config_padrao["escala_mao_longe"]
                prox = valor if opcao == "2" else self.config_padrao["escala_mao_prox"]
                if valor <= 0 or longe >= prox:
                    input("\n[ERRO] O valor deve ser > 0 e 'longe' menor que 'proxima'! Enter...")
                    continue
                self.config_padrao[chave] = valor
            elif opcao == "4":
                break
            elif opcao == "99":
                self.sair()
            else:
                input("\nOpcao invalida! Pressione Enter...")

    def iniciar_teremim(self):
        while True:
            self.limpar_tela()
            print("=" * 50)
            print("          INICIAR TEREMIM           ")
            print("1 - Modo livre")
            print("2 - Modo escala (pentatonica)")
            print("3 - Modo blues")
            print("4 - Modo cromatico")
            print("5 - Modo diatonico")
            print("6 - Voltar")
            print("99 - Sair")
            print("=" * 50)
            opcao = input(">> Escolha uma opcao: ").strip()

            if opcao in ("1", "2", "3", "4", "5"):
                self.limpar_tela()
                modo = {"1": "livre", "2": "escala", "3": "blues",
                        "4": "cromatica", "5": "diatonica"}[opcao]
                app = Teremim(self.config_padrao, modo=modo)
                app.iniciar()   # type: ignore
            elif opcao == "6":
                break
            elif opcao == "99":
                self.sair()
            else:
                input("\nOpcao invalida! Pressione Enter...")

    def exibir_menu(self):
        print("=" * 50)
        print("          TEREMIM VIRTUAL           ")
        print("=" * 50)
        print(
            f"1 - Configuracoes de resolucao | "
            f"[ Padrao tela cheia - {self.config_padrao['largura']}x{self.config_padrao['altura']} ]"
        )
        print(
            f"2 - Alterar ID da Camera (Video) | "
            f"[ Padrao {self.config_padrao['camera']} ]"
        )
        print(
            f"3 - Configuracoes do Dispositivo de Som | "
            f"[ Padrao {self.config_padrao['som']} ]"
        )
        print(
            f"4 - Calibrar distancia | "
            f"[ longe {self.config_padrao['escala_mao_longe']} / "
            f"proxima {self.config_padrao['escala_mao_prox']} ]"
        )
        print("5 - INICIAR TEREMIM")
        print("99 - Sair")
        print("=" * 50)

    def iniciar(self):
        while True:
            self.limpar_tela()
            self.exibir_menu()
            opcao = input(">> Escolha uma opcao: ").strip()

            if opcao == "1":
                self.configurar_resolucao()
            elif opcao == "2":
                try:
                    self.config_padrao["camera"] = int(
                        input("\nDigite o ID da camera: ")
                    )
                except ValueError:
                    input("\n[ERRO] Digite um numero! Enter...")
            elif opcao == "3":
                self.configurar_audio()
            elif opcao == "4":
                self.configurar_calibracao()
            elif opcao == "5":
                self.iniciar_teremim()
            elif opcao == "99":
                self.sair()
            else:
                input("\nOpcao invalida! Pressione Enter...")


if __name__ == "__main__":
    menu = MenuTeremim()
    menu.iniciar()
