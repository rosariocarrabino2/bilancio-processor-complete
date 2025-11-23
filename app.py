"""
Bilancio Processor - Flask Web Application
Automatizza l'estrazione e riclassificazione di bilanci italiani
"""

from flask import Flask, render_template, request, send_file, flash, redirect, url_for, session
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import pandas as pd
from parsers import detector
from decimal import Decimal

app = Flask(__name__)
app.secret_key = 'bilancio-processor-2024-secret-key-change-in-production'

# Configurazione
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'pdf'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# Crea directory se non esistono
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def create_excel_output(accounts, validation, output_path):
    """Crea file Excel con i dati estratti"""
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Sheet 1: Bilancio pulito
        all_accounts = []
        for section in ['ATTIVO', 'PASSIVO', 'COSTI', 'RICAVI']:
            for acc in accounts[section]:
                all_accounts.append({
                    'Codice': acc['code'],
                    'Descrizione': acc['desc'],
                    'Sezione': section,
                    'Importo': float(acc['amount'])
                })
        
        df = pd.DataFrame(all_accounts)
        df.to_excel(writer, sheet_name='Bilancio Pulito', index=False)
        
        # Sheet 2: Riepilogo
        summary_data = {
            'Voce': ['ATTIVO', 'PASSIVO', 'UTILE SP', '', 'RICAVI', 'COSTI', 'UTILE CE', '', 'Differenza', 'Quadrato'],
            'Importo': [
                float(validation['attivo']),
                float(validation['passivo']),
                float(validation['utile_sp']),
                None,
                float(validation['ricavi']),
                float(validation['costi']),
                float(validation['utile_ce']),
                None,
                float(validation['differenza']),
                'SÌ' if validation['quadrato'] else 'NO'
            ]
        }
        
        df_summary = pd.DataFrame(summary_data)
        df_summary.to_excel(writer, sheet_name='Riepilogo', index=False)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        flash('Nessun file selezionato', 'error')
        return redirect(url_for('index'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('Nessun file selezionato', 'error')
        return redirect(url_for('index'))
    
    if file and allowed_file(file.filename):
        # Salva file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        upload_filename = f"{timestamp}_{filename}"
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], upload_filename)
        file.save(upload_path)
        
        try:
            # Rileva formato
            formato = detector.detect_format(upload_path)
            
            if formato == 'UNKNOWN':
                flash('Formato PDF non riconosciuto. Supportati: TIPO A (TeamSystem) e TIPO B (EasyThema)', 'error')
                os.remove(upload_path)
                return redirect(url_for('index'))
            
            # Estrai dati
            parser = detector.get_parser_module(formato)
            accounts = parser.extract_accounts(upload_path)
            validation = parser.validate_extraction(accounts)
            
            # Crea Excel output
            output_filename = f"bilancio_pulito_{timestamp}.xlsx"
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
            create_excel_output(accounts, validation, output_path)
            
            # Salva info in session
            session['last_processing'] = {
                'formato': formato,
                'output_file': output_filename,
                'validation': {
                    'quadrato': validation['quadrato'],
                    'utile_sp': float(validation['utile_sp']),
                    'utile_ce': float(validation['utile_ce']),
                    'differenza': float(validation['differenza']),
                    'totale_conti': validation['totale_conti']
                }
            }
            
            # Cleanup upload file
            os.remove(upload_path)
            
            return redirect(url_for('result'))
            
        except Exception as e:
            flash(f'Errore durante l\'elaborazione: {str(e)}', 'error')
            if os.path.exists(upload_path):
                os.remove(upload_path)
            return redirect(url_for('index'))
    
    flash('Tipo di file non permesso. Solo PDF.', 'error')
    return redirect(url_for('index'))

@app.route('/result')
def result():
    if 'last_processing' not in session:
        return redirect(url_for('index'))
    
    return render_template('result.html', data=session['last_processing'])

@app.route('/download/<filename>')
def download_file(filename):
    return send_file(
        os.path.join(app.config['OUTPUT_FOLDER'], filename),
        as_attachment=True
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
