import os
import asyncio
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from models import db, Speaker, ProcessingLog, ApiKey
from processor import VoiceProcessor
from functools import wraps
from dotenv import load_dotenv
import tempfile

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configurações
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(BASE_DIR, 'voz_ativa.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()
app.config['SECRET_KEY'] = os.getenv('API_KEY', 'default_secret')

db.init_app(app)

# Inicializar Processador de Voz
processor = VoiceProcessor()

with app.app_context():
    db.create_all()

# Decorador para API Key
def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-KEY')
        if not api_key:
            return jsonify({"erro": "Chave de API ausente."}), 401
        
        # Verifica no banco de dados
        key_exists = ApiKey.query.filter_by(key=api_key).first()
        # Fallback para a master key do .env
        is_master = api_key == app.config['SECRET_KEY']
        
        if key_exists or is_master:
            return f(*args, **kwargs)
            
        return jsonify({"erro": "Acesso não autorizado. Chave de API inválida."}), 401
    return decorated

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate-key', methods=['POST'])
def generate_api_key():
    import secrets
    data = request.json or {}
    label = data.get('label', 'Nova Chave')
    new_key = f"wa_{secrets.token_hex(16)}"
    
    api_key = ApiKey(key=new_key, label=label)
    db.session.add(api_key)
    db.session.commit()
    
    return jsonify({"sucesso": True, "key": new_key, "label": label})

@app.route('/keys', methods=['GET'])
def list_api_keys():
    keys = ApiKey.query.all()
    return jsonify([k.to_dict() for k in keys])

@app.route('/upload', methods=['POST'])
# Opcional: require_api_key aqui se for uso externo direto
def handle_upload():
    if 'audio' not in request.files:
        return jsonify({"erro": "Nenhum arquivo de áudio enviado"}), 400
    
    audio_file = request.files['audio']
    filename = secure_filename(audio_file.filename)
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    audio_file.save(temp_path)
    
    try:
        # 1. Transcrição e Tradução (Restrito a PT e EN)
        transcription, lang = processor.transcribe(temp_path)
        
        # Só traduz se não for EN (queremos tradução para EN como padrão do Whisper)
        translation, _ = processor.transcribe(temp_path, task="translate")
        
        # 2. Identificação de Orador
        new_embedding = processor.extract_embedding(temp_path)
        known_speakers = Speaker.query.all()
        speaker, confidence = processor.identify_speaker(new_embedding, known_speakers)
        
        os.remove(temp_path)
        
        response = {
            "transcricao": transcription,
            "traducao": translation,
            "orador_detectado": speaker.name if speaker else "Desconhecido",
            "confianca": f"{confidence:.2%}" if speaker else "N/A",
            "score_confianca": confidence,
            "novo_embedding": new_embedding if not speaker else None,
            "idioma": lang
        }
        
        # Log no Banco
        log = ProcessingLog(
            filename=filename,
            transcription=transcription,
            translation=translation,
            detected_speaker_id=speaker.id if speaker else None,
            confidence=confidence
        )
        db.session.add(log)
        db.session.commit()
        
        return jsonify(response)
    
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/api/process', methods=['POST'])
@require_api_key
def api_process():
    """Endpoint simplificado para uso externo via API Key"""
    return handle_upload()

@app.route('/tts', methods=['POST'])
@require_api_key
def text_to_speech():
    data = request.json
    text = data.get('texto')
    lang = data.get('idioma', 'pt-BR')  # 'pt-BR' ou 'en-US'
    voice_type = data.get('voz', 'female')  # 'male' ou 'female'
    
    if not text:
        return jsonify({"erro": "Texto é obrigatório"}), 400
    
    if lang not in ['pt-BR', 'en-US']:
        return jsonify({"erro": "Idioma não suportado. Use 'pt-BR' ou 'en-US'."}), 400

    output_filename = f"tts_{os.urandom(4).hex()}.mp3"
    output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
    
    try:
        # Rodar async no loop do Flask
        asyncio.run(processor.speak(text, voice_type, lang, output_path))
        return send_file(output_path, as_attachment=True)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/enroll', methods=['POST'])
def enroll_speaker():
    data = request.json
    name = data.get('nome')
    embedding = data.get('embedding')
    
    if not name or not embedding:
        return jsonify({"erro": "Nome e embedding são obrigatórios"}), 400
    
    if Speaker.query.filter_by(name=name).first():
        return jsonify({"erro": "Este nome já está cadastrado."}), 400
    
    speaker = Speaker(name=name)
    speaker.embedding_vector = embedding
    db.session.add(speaker)
    db.session.commit()
    
    return jsonify({"sucesso": True, "speaker": speaker.to_dict()})

@app.route('/speakers', methods=['GET'])
def list_speakers():
    speakers = Speaker.query.all()
    return jsonify([s.to_dict() for s in speakers])

if __name__ == '__main__':
    app.run(debug=True, port=int(os.getenv('PORT', 5001)), host=os.getenv('HOST', '0.0.0.0'))
