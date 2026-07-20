import telebot
import boto3
import time
import requests
import json
from jira_tools import move_task, create_task # Importamos las funciones que ya hiciste

TELEGRAM_TOKEN = "8926929501:AAF-KZXVd3_B4ni-Eb26OPZ1LxIqLwhUhaM"
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# Clientes de AWS (asegúrate de tener tus credenciales de AWS configuradas en tu PC)
transcribe = boto3.client('transcribe', region_name='us-east-1')
bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')

def interpretar_con_bedrock(texto_usuario):
    """Usa Amazon Nova Lite para extraer la intención y devolver un JSON estructurado"""
    prompt = f"""
    Eres un asistente de productividad. El usuario te ha dictado lo siguiente: "{texto_usuario}"
    
    Tu trabajo es extraer la intención. Responde ÚNICAMENTE en formato JSON con la siguiente estructura:
    Si quiere mover una tarea: {{"accion": "mover", "ticket": "KAN-X", "estado": "In Progress"}}
    Si quiere crear una tarea: {{"accion": "crear", "resumen": "Título de la tarea"}}
    
    No incluyas texto adicional ni saludos, solo el bloque JSON.
    """
    
    # Usamos la API Converse que es ideal para la familia Nova
    response = bedrock.converse(
        modelId='amazon.nova-lite-v1:0',
        messages=[{
            "role": "user",
            "content": [{"text": prompt}]
        }]
    )
    
    respuesta_texto = response['output']['message']['content'][0]['text']
    
    # Limpiamos los backticks de Markdown por si Nova los añade
    respuesta_limpia = respuesta_texto.replace('```json', '').replace('```', '').strip()
    return json.loads(respuesta_limpia)

@bot.message_handler(content_types=['voice'])
def handle_voice(message):
    bot.reply_to(message, "🎙️ Audio recibido. Analizando con Amazon Nova...")
    
    # 1. Descargamos el audio de Telegram
    file_info = bot.get_file(message.voice.file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    
    # MOCK PARA EL HACKATHON:
    # Simulamos que ya pasamos el audio por Amazon Transcribe.
    # En tu prueba, cambia el "KAN-X" por un ticket real que tengas en "To Do"
    texto_transcrito = "Hola, mueve mi tarea KAN-11 a la columna de In Progress, por favor" 
    
    bot.send_message(message.chat.id, f"📝 Texto detectado: '{texto_transcrito}'\nProcesando...")
    
    # 2. Pasamos el texto a Bedrock Nova
    try:
        instrucciones = interpretar_con_bedrock(texto_transcrito)
        
        # 3. Ejecutar la acción en Jira
        if instrucciones['accion'] == 'mover':
            resultado = move_task(instrucciones['ticket'], instrucciones['estado'])
            bot.send_message(message.chat.id, f"✅ Acción completada: {resultado}")
            
        elif instrucciones['accion'] == 'crear':
            resultado = create_task(instrucciones['resumen'])
            bot.send_message(message.chat.id, f"✅ Tarea creada con éxito: {resultado['key']}")
            
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Hubo un error en la ejecución: {str(e)}")

@bot.message_handler(content_types=['text'])
def handle_text(message):
    bot.reply_to(message, "📝 Procesando instrucción con Amazon Nova...")
    
    try:
        instrucciones = interpretar_con_bedrock(message.text)
        
        if instrucciones['accion'] == 'mover':
            resultado = move_task(instrucciones['ticket'], instrucciones['estado'])
            bot.send_message(message.chat.id, f"✅ Acción completada: {resultado}")
            
        elif instrucciones['accion'] == 'crear':
            resultado = create_task(instrucciones['resumen'])
            bot.send_message(message.chat.id, f"✅ Tarea creada con éxito: {resultado['key']}")
            
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Hubo un error en la ejecución: {str(e)}")
print("🤖 Agente Nova escuchando audios...")
bot.polling()