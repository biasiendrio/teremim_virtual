# Configuração do Ambiente (Python 3.11)

Guia de configuração de um ambiente **Anaconda** com Python 3.11.

## 📋 Pré-requisitos

- [Anaconda](https://www.anaconda.com/download) ou [Miniconda](https://docs.conda.io/en/latest/miniconda.html) instalado
- Linux (testado em distribuições baseadas em Debian/Ubuntu)

---

## Gerenciamento do ambiente Conda

### Criar o ambiente

```bash
conda create -n <nome> python=3.11
```

### Ativar / desativar o ambiente

```bash
conda activate <nome>
conda deactivate
```

### Listar e remover ambientes

```bash
# Listar ambientes existentes
conda env list

# Remover um ambiente
conda env remove --name <nome>
```

---

## Instalação das bibliotecas

> Execute os comandos abaixo com o ambiente **ativado** (`conda activate <nome>`).

### Bibliotecas de som

```bash
conda install -c conda-forge portaudio numpy -y
pip install sounddevice
```

> **Observação:** caso ocorra erro ao importar o `sounddevice`, pode ser necessário instalar as dependências do sistema:
>
> ```$
> sudo apt-get install libportaudio2 libasound2-dev
> ```

### Bibliotecas de rastreamento de mãos

```bash
conda install -c conda-forge opencv numpy matplotlib -y
pip install --upgrade pip
pip install mediapipe==0.10.11
pip install "protobuf<4.21.0"
```

> **Importante:** a versão `mediapipe==0.10.11` e o `protobuf<4.21.0` são fixados para garantir compatibilidade entre as bibliotecas.

---

## Instalação completa (tudo de uma vez)

```bash
conda create -n <nome> python=3.11 -y
conda activate <nome>

conda install -c conda-forge portaudio opencv numpy matplotlib -y
pip install --upgrade pip
pip install mediapipe==0.10.11
pip install "protobuf<4.21.0"
pip install sounddevice
pip install cvzone
```

