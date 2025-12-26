import streamlit as st
import pandas as pd
import sqlite3
import hashlib
from datetime import datetime

# --- CONFIGURATION ---
DB_FILE = 'gestion_commandes.db'

# --- SÉCURITÉ (HASHAGE MOT DE PASSE) ---
def hash_password(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def verifier_utilisateur(username, password):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT password FROM utilisateurs WHERE username = ?', (username,))
    data = c.fetchone()
    conn.close()
    if data:
        return data[0] == hash_password(password)
    return False

# --- BASE DE DONNÉES ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Table des commandes
    c.execute('''
        CREATE TABLE IF NOT EXISTS commandes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            agent TEXT,
            client TEXT,
            montant_ht REAL,
            tva REAL,
            total_ttc REAL
        )
    ''')
    
    # Table des utilisateurs
    c.execute('''
        CREATE TABLE IF NOT EXISTS utilisateurs (
            username TEXT PRIMARY KEY,
            password TEXT
        )
    ''')
    
    # Création admin par défaut (si n'existe pas)
    c.execute('SELECT * FROM utilisateurs WHERE username = "admin"')
    if not c.fetchone():
        # Login: admin / Pass: admin123
        c.execute('INSERT INTO utilisateurs (username, password) VALUES (?, ?)', 
                  ("admin", hash_password("admin123")))
        
    conn.commit()
    conn.close()

def ajouter_commande(agent, client, montant_ht, tva, total_ttc):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    date_actuelle = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''
        INSERT INTO commandes (date, agent, client, montant_ht, tva, total_ttc)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (date_actuelle, agent, client, montant_ht, tva, total_ttc))
    conn.commit()
    conn.close()

def lire_donnees():
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT * FROM commandes ORDER BY id DESC", conn)
    conn.close()
    return df

# --- PAGES DE L'APPLICATION ---

def login_page():
    st.markdown("<h1 style='text-align: center;'>🔒 Connexion</h1>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1,2,1])
    
    with col2:
        with st.form("login_form"):
            username = st.text_input("Identifiant")
            password = st.text_input("Mot de passe", type="password")
            submit = st.form_submit_button("Se connecter", use_container_width=True)
            
            if submit:
                if verifier_utilisateur(username, password):
                    st.session_state['logged_in'] = True
                    st.session_state['username'] = username
                    st.rerun()
                else:
                    st.error("Accès refusé.")

def main_app():
    st.sidebar.success(f"Connecté en tant que : **{st.session_state['username']}**")
    if st.sidebar.button("Déconnexion"):
        st.session_state['logged_in'] = False
        st.rerun()

    st.title("📊 Gestion des Commandes")
    st.markdown("---")

    # Onglets pour organiser l'affichage
    tab1, tab2 = st.tabs(["📝 Nouvelle Saisie", "🗃️ Historique & Export"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            client = st.text_input("Nom du Client")
            montant_ht = st.number_input("Montant HT (€)", min_value=0.0, step=10.0)
        with col2:
            taux_tva = st.selectbox("Taux de TVA", [20, 10, 5.5, 0])
            st.write("---")
            
        if st.button("Enregistrer la commande", type="primary"):
            if client:
                valeur_tva = montant_ht * (taux_tva / 100)
                total_ttc = montant_ht + valeur_tva
                
                ajouter_commande(st.session_state['username'], client, montant_ht, valeur_tva, total_ttc)
                st.success(f"✅ Commande pour {client} sauvegardée ! (Total: {total_ttc:.2f} €)")
            else:
                st.warning("Veuillez entrer un nom de client.")

    with tab2:
        df = lire_donnees()
        st.dataframe(df, use_container_width=True)
        
        st.download_button(
            "📥 Télécharger en Excel (CSV)",
            df.to_csv(index=False).encode('utf-8'),
            "export_commandes.csv",
            "text/csv"
        )

# --- LANCEMENT ---
if __name__ == "__main__":
    st.set_page_config(page_title="App Gestion", layout="wide")
    init_db()
    
    if 'logged_in' not in st.session_state:
        st.session_state['logged_in'] = False
        
    if not st.session_state['logged_in']:
        login_page()
    else:
        main_app()
