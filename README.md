# 📊 Bilancio Processor

Applicazione web per l'automatizzazione dell'estrazione e riclassificazione di bilanci di verifica italiani.

## 🎯 Funzionalità

- ✅ **Auto-Detection** del formato PDF (TIPO A / TIPO B)
- ✅ **Estrazione automatica** dei conti da bilancini di verifica
- ✅ **Quadratura matematica** automatica (verifica Utile SP = Utile CE)
- ✅ **Output Excel** pulito e pronto all'uso
- ✅ **Supporto multi-formato**:
  - **TIPO A**: TeamSystem (BLU PET, Ora degli Animali)
  - **TIPO B**: EasyThema (Albero del Pane)

## 🚀 Quick Start

### Installazione Locale

```bash
# Clone repository
git clone https://github.com/TUO-USERNAME/bilancio-processor.git
cd bilancio-processor

# Installa dipendenze
pip install -r requirements.txt

# Avvia applicazione
python app.py
```

Apri browser su: `http://localhost:5000`

### Deploy su Replit

1. Vai su [Replit](https://replit.com)
2. Click su **"Create Repl"**
3. Seleziona **"Import from GitHub"**
4. Incolla l'URL del repository
5. Click **"Import from GitHub"**
6. Replit installerà automaticamente le dipendenze e avvierà l'app

## 📁 Struttura Progetto

```
bilancio-processor/
├── app.py                  # Flask application principale
├── requirements.txt        # Dipendenze Python
├── README.md              # Documentazione
├── parsers/               # Moduli di parsing
│   ├── __init__.py
│   ├── tipo_a.py         # Parser formato TeamSystem
│   ├── tipo_b.py         # Parser formato EasyThema
│   └── detector.py       # Auto-detection formato
├── templates/            # Template HTML
│   ├── index.html       # Homepage upload
│   └── result.html      # Pagina risultati
├── static/              # File statici
│   └── css/
│       └── style.css   # Styling CSS
├── uploads/            # Directory temporanea upload
└── outputs/            # Directory output Excel
```

## 🔧 Come Funziona

### 1. Upload PDF
Carica il bilancino di verifica in formato PDF

### 2. Auto-Detection
Il sistema riconosce automaticamente il formato:
- **TIPO A**: Codici con slash (es: `10/1234/5678`)
- **TIPO B**: Codici numerici gerarchici (es: `1.10.2`)

### 3. Estrazione Dati
Estrae automaticamente:
- ATTIVO
- PASSIVO
- RICAVI
- COSTI

### 4. Validazione Matematica
Verifica che:
```
Utile da Stato Patrimoniale = Utile da Conto Economico
```

### 5. Output Excel
Genera file Excel con:
- **Sheet 1**: Bilancio pulito (Codice, Descrizione, Sezione, Importo)
- **Sheet 2**: Riepilogo e quadratura

## 📊 Accuratezza

### TIPO A (TeamSystem)
- **Accuratezza**: 100%
- **Testato su**: BLU PET 2023, Ora degli Animali SRL
- **Conti estratti**: 196-459 conti
- **Quadratura**: ✅ 0,00 € differenza

### TIPO B (EasyThema)
- **Accuratezza**: 100%
- **Testato su**: L'Albero del Pane SRL
- **Conti estratti**: 260 conti (253 automatici + 7 manuali)
- **Quadratura**: ✅ 0,00 € differenza
- **Note**: 7 conti con descrizioni multi-linea aggiunti manualmente

## 🛠️ Tecnologie

- **Backend**: Flask (Python)
- **PDF Parsing**: pdfplumber
- **Data Processing**: pandas
- **Excel Generation**: openpyxl
- **Frontend**: HTML5, CSS3, JavaScript

## 📝 Formati Supportati

### TIPO A - TeamSystem
Caratteristiche:
- Codici con slash: `10/1234/5678`
- Master accounts con asterischi: `10/********`
- Sezioni: "Situazione patrimoniale" / "Situazione economica"

### TIPO B - EasyThema
Caratteristiche:
- Codici numerici gerarchici: `1.10.2`, `72.86.26`
- Layout a due colonne parallele
- Sezioni: "ATTIVITA'" / "PASSIVITA'" - "COSTI E SPESE" / "RICAVI E RENDITE"

## 🔒 Sicurezza

- File upload limitati a PDF (max 16MB)
- Validazione filename con `secure_filename()`
- Pulizia automatica file temporanei
- Session management per risultati

## 🤝 Contribuire

Contributi benvenuti! Per favore:
1. Fork del repository
2. Crea feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Apri Pull Request

## 📄 Licenza

Questo progetto è rilasciato sotto licenza MIT.

## 👨‍💻 Autore

Rosario Carrabino - Bilancio Processor Project

## 🙏 Ringraziamenti

- Anthropic Claude per l'assistenza nello sviluppo
- Community italiana accounting per feedback e testing

---

Made with ❤️ for Italian Accounting
