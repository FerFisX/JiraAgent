import os
import requests
from requests.auth import HTTPBasicAuth
import telebot

# --- VARIABLES DE ENTORNO ---
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID')
JIRA_URL = os.environ.get('JIRA_URL')
JIRA_USER = os.environ.get('JIRA_USER')
JIRA_TOKEN = os.environ.get('JIRA_TOKEN')
PROJECT_KEY = os.environ.get('PROJECT_KEY')

# --- CONFIGURACIÓN ---
bot = telebot.TeleBot(TELEGRAM_TOKEN)
auth = HTTPBasicAuth(JIRA_USER, JIRA_TOKEN)
headers = {"Accept": "application/json", "Content-Type": "application/json"}

def get_tasks():
    search_url = f"{JIRA_URL}/search/jql"
    parametros = {
        "jql": f"project = {PROJECT_KEY}",
        "fields": "status,summary"
    }
    response = requests.get(search_url, headers=headers, auth=auth, params=parametros)
    if response.status_code != 200:
        print(f"Error de Jira: {response.text}")
        return []
    return response.json().get('issues', [])

def lambda_handler(event, context):
    try:
        issues = get_tasks()
        
        if not issues:
            bot.send_message(TELEGRAM_CHAT_ID, "No hay tareas registradas. ¡Tómate un descanso!")
            return {'statusCode': 200, 'body': 'Sin tareas'}

        # Diccionarios para guardar los títulos de las tareas
        tareas_in_progress = []
        tareas_to_do = []
        conteo_done = 0

        for issue in issues:
            # Extraemos los campos de forma segura
            fields = issue.get('fields', {})
            status = fields.get('status', {}).get('name', 'Desconocido')
            summary = fields.get('summary', 'Sin título')
            key = issue.get('key', 'UNK') # El código del ticket, ej. KAN-1
            
            # Clasificamos
            if status == "In Progress":
                tareas_in_progress.append(f"• [{key}] {summary}")
            elif status == "To Do":
                tareas_to_do.append(f"• [{key}] {summary}")
            elif status == "Done":
                conteo_done += 1

        # Construir el mensaje formateado para Telegram
        mensaje = "📊 *Reporte Automático de Jira*\n\n"
        
        mensaje += f"✅ *Tareas Completadas (Done):* {conteo_done}\n\n"
        
        mensaje += f"🚧 *En Progreso ({len(tareas_in_progress)}):*\n"
        if tareas_in_progress:
            mensaje += "\n".join(tareas_in_progress) + "\n\n"
        else:
            mensaje += "No tienes tareas en progreso.\n\n"
            
        mensaje += f"📌 *Pendientes ({len(tareas_to_do)}):*\n"
        if tareas_to_do:
            mensaje += "\n".join(tareas_to_do)
        else:
            mensaje += "No tienes tareas pendientes."
        
        # Enviar el mensaje a Telegram
        bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=mensaje, parse_mode="Markdown")
            
        print("Reporte detallado enviado con éxito.")
        return {'statusCode': 200, 'body': 'Reporte enviado'}
        
    except Exception as e:
        print(f"Error en Lambda: {e}")
        return {'statusCode': 500, 'body': str(e)}