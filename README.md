# WBO tecnologia - Voz Ativa

Este é um motor de IA open-source completo para transcrição, tradução, identificação de oradores (biometria de voz) e síntese de voz neural (TTS).

## 🚀 Funcionalidades

- **Transcrição Multilíngue**: Conversão de fala em texto com alta precisão (Whisper).
- **Tradução Automática**: Tradução em tempo real para Inglês.
- **Biometria de Voz**: Identifique quem está falando. Se o sistema não reconhecer a voz, você pode nomeá-la e ela será lembrada no banco de dados.
- **Síntese de Voz (TTS)**: Vozes neurais masculinas e femininas perfeitas em Português (Brasil) e Inglês (EUA).
- **API Segura**: Proteção por chave de API (`X-API-KEY`) para uso em sistemas externos.
- **Interface Premium**: Dashboard moderno em Glassmorphism com suporte a gravação direta no navegador.

## 🛠️ Tecnologias Utilizadas

- **Backend**: Python / Flask
- **IA/ML**: 
  - `faster-whisper`: Transcrição e Tradução.
  - `speechbrain`: Reconhecimento de Orador (ECAPA-TDNN).
  - `edge-tts`: Síntese de voz neural de alta qualidade.
- **Banco de Dados**: SQLite com SQLAlchemy.
- **Frontend**: HTML5 / Vanilla CSS / JavaScript (Inter, Lucide Icons).

## 📦 Como Instalar

```bash
# Clone o repositório
git clone https://github.com/willian-cell/An-lise-de-V-z.git
cd An-lise-de-V-z

# Instale as dependências
pip install -r requirements.txt

# Configure o .env
# Edite o arquivo .env e defina sua API_KEY
```

## 🏃 Como Rodar

```bash
python run.py
```

Acesse `http://localhost:5001` no seu navegador.

## 🔑 Uso da API (Sistemas Externos)

Para utilizar a API em outros sistemas, envie a chave definida no `.env` no cabeçalho:

**Endpoint de TTS:**
`POST /tts`
Body: `{"texto": "Olá mundo", "idioma": "pt-BR", "voz": "female"}`
Headers: `X-API-KEY: sua_chave_aqui`

## 🧑‍💻 Sobre o Desenvolvedor

**Willian Batista Oliveira**  
*Desenvolvedor de Sistemas Sênior & Especialista em IA Aplicada*

Fundador da **WBO Tecnologia**, Willian acredita no poder de compartilhar criações tecnológicas para o benefício coletivo. Idealizador de projetos como o [Alfabetizando](https://afabetizando.vercel.app), criou o **Voz Ativa** para democratizar o reconhecimento vocal e garantir a segurança nas interações humanas mediadas por máquinas.

- 🔗 [LinkedIn](https://www.linkedin.com/in/willian-batista-oliveira-4ba31143)
- 🏢 **WBO Tecnologia**

---
Desenvolvido por Willian Batista Oliveira & Antigravity AI.
