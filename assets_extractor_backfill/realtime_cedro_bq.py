import socket
import time
import threading
from datetime import datetime, timedelta
from google.cloud import bigquery
from dotenv import load_dotenv
import os

load_dotenv()

# ================= CONFIGURAÇÕES =================
CEDRO_HOST = os.getenv("CEDRO_HOST")
CEDRO_PORT = 81
CEDRO_USER = os.getenv("CEDRO_USER")
CEDRO_PASS = os.getenv("CEDRO_PASS")

# Lista de ativos para monitorar em TEMPO REAL
LISTA_ATIVOS = [
    "PRIO3", "BBAS3", "BBDC4", "OIBR3"
]

BQ_PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
BQ_DATASET = os.getenv("CEDRO_DATASET")
BQ_TABLE = os.getenv("CEDRO_TABLE")
TABLE_ID = f"{BQ_PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}"

# ================= ESTADO EM MEMÓRIA =================
# Dicionário global que guarda o candle de 1 minuto que está sendo "desenhado" agora
candles_atuais = {}
lock_candles = threading.Lock()

def init_candle(symbol, minute_str):
    """Cria a estrutura inicial vazia para um novo candle de 1 minuto."""
    return {
        "symbol": symbol,
        "ts": minute_str,
        "open_price": None,
        "high": None,
        "low": None,
        "close_price": None,
        "previous_close": None,
        "trades_count": 0,
        "volume_quantity": 0,
        "volume_financial": 0.0,
        # Variáveis internas para calcular a diferença de volume/trades do SQT (que envia o acumulado do dia)
        "_last_accum_trades": None,
        "_last_accum_vol_qty": None,
        "_last_accum_vol_fin": None
    }

# ================= THREAD 1: PERSISTÊNCIA (BIGQUERY) =================
def bq_writer_thread():
    """Roda em background e a cada virada de minuto (00s) salva os dados no BQ."""
    bq_client = bigquery.Client()
    print("[THREAD BQ] Iniciada. Aguardando virada de minuto...")
    
    while True:
        agora = datetime.now()
        # Calcula quantos segundos faltam para o próximo minuto exato (ex: 10:05:00)
        segundos_para_virar = 60 - agora.second
        time.sleep(segundos_para_virar) 
        
        # O minuto acabou de virar!
        minuto_fechado = agora.replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:00")
        novo_minuto = (agora + timedelta(minutes=1)).replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:00")
        
        linhas_para_salvar = []
        
        # Trava o dicionário rapidinho para "bater a foto" e limpar para o próximo minuto
        with lock_candles:
            for symbol, candle in list(candles_atuais.items()):
                # Só gera um candle se ocorreu pelo menos 1 negócio neste minuto (open_price foi preenchido)
                if candle["open_price"] is not None:
                    registro = {
                        "symbol": candle["symbol"],
                        "ts": candle["ts"], # Será igual a minuto_fechado se o script iniciou no momento certo
                        "open_price": candle["open_price"],
                        "high": candle["high"],
                        "low": candle["low"],
                        "close_price": candle["close_price"],
                        "previous_close": candle["previous_close"],
                        "trades_count": candle["trades_count"],
                        "volume_quantity": candle["volume_quantity"],
                        "volume_financial": candle["volume_financial"],
                        "is_after_market": 0 # Pode ser ajustado se (17 < hora < 18)
                    }
                    linhas_para_salvar.append(registro)
                    
                # Cria o esqueleto para o minuto que está começando agora
                novo_candle = init_candle(symbol, novo_minuto)
                # Repassa os acumuladores e fechamento anterior para não perder a conta da Cedro
                novo_candle["_last_accum_trades"] = candle["_last_accum_trades"]
                novo_candle["_last_accum_vol_qty"] = candle["_last_accum_vol_qty"]
                novo_candle["_last_accum_vol_fin"] = candle["_last_accum_vol_fin"]
                novo_candle["previous_close"] = candle["previous_close"]
                
                candles_atuais[symbol] = novo_candle
                
        # Envia para o BigQuery (Fora do lock para não travar o socket enquanto envia)
        if linhas_para_salvar:
            print(f"\n[BQ] Salvando {len(linhas_para_salvar)} candles do minuto {minuto_fechado}...")
            errors = bq_client.insert_rows_json(TABLE_ID, linhas_para_salvar)
            if errors:
                print(f"[ERRO BQ] Falha na inserção: {errors}")
            else:
                print(f"[BQ] {len(linhas_para_salvar)} candles salvos com sucesso!")


# ================= THREAD 2: LISTENER SOCKET (CEDRO) =================
def process_sqt_message(msg):
    """
    Transforma a mensagem de streaming em OHLCV.
    Ex: T:PETR4:101758:2:35.50:8:1500:9:50000:10:1750000.0:13:34.8!
    """
    partes = msg.replace("!", "").strip().split(":")
    if len(partes) < 3: 
        return
    
    symbol = partes[1]
    
    # Se recebermos atualização de um ativo que não estamos monitorando na lista atual
    if symbol not in LISTA_ATIVOS:
        return
    
    agora_minuto = datetime.now().replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:00")
    
    with lock_candles:
        if symbol not in candles_atuais:
            candles_atuais[symbol] = init_candle(symbol, agora_minuto)
            
        candle = candles_atuais[symbol]
        
        # Parse dos índices dinâmicos do SQT (Pula de 2 em 2: índice:valor)
        i = 3
        while i < len(partes) - 1:
            idx = partes[i]
            try:
                val = float(partes[i+1])
            except ValueError:
                val = 0.0
            
            if idx == "2": # Preço do último negócio
                if candle["open_price"] is None:
                    candle["open_price"] = val
                    candle["high"] = val
                    candle["low"] = val
                else:
                    candle["high"] = max(candle["high"], val)
                    candle["low"] = min(candle["low"], val)
                candle["close_price"] = val
                
            elif idx == "13": # Preço de fechamento do dia anterior
                candle["previous_close"] = val
                
            elif idx == "8": # Quantidade de negócios realizados (Acumulado)
                accum = int(val)
                if candle["_last_accum_trades"] is not None:
                    diff = accum - candle["_last_accum_trades"]
                    if diff > 0: candle["trades_count"] += diff
                candle["_last_accum_trades"] = accum
                
            elif idx == "9": # Volume acumulado dos negócios (Quantidade Papéis)
                accum = int(val)
                if candle["_last_accum_vol_qty"] is not None:
                    diff = accum - candle["_last_accum_vol_qty"]
                    if diff > 0: candle["volume_quantity"] += diff
                candle["_last_accum_vol_qty"] = accum
                
            elif idx == "10": # Volume financeiro dos negócios
                accum = float(val)
                if candle["_last_accum_vol_fin"] is not None:
                    diff = accum - candle["_last_accum_vol_fin"]
                    if diff > 0: candle["volume_financial"] += diff
                candle["_last_accum_vol_fin"] = accum
                
            i += 2

def main():
    print("Iniciando Listener Real-Time Cedro -> BigQuery...")
    
    # 1. Inicia a Thread que salva no banco a cada 1 minuto
    writer = threading.Thread(target=bq_writer_thread, daemon=True)
    writer.start()
    
    # 2. Conecta no Socket
    while True:
        try:
            print(f"\n[SOCKET] Conectando em {CEDRO_HOST}:{CEDRO_PORT}...")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(60.0) # Timeout alto pois o Push é constante
            sock.connect((CEDRO_HOST, CEDRO_PORT))
            
            sock.sendall(b"\r\n") # Wake up
            
            def read_until(keyword):
                buffer = ""
                while keyword not in buffer:
                    chunk = sock.recv(1024).decode('utf-8', errors='ignore')
                    if not chunk:
                        raise ConnectionError("Conexão fechada.")
                    buffer += chunk
                return buffer

            read_until("Username:")
            sock.sendall(f"{CEDRO_USER}\r\n".encode('utf-8'))
            
            read_until("Password:")
            sock.sendall(f"{CEDRO_PASS}\r\n".encode('utf-8'))
            
            read_until("You are connected")
            print("[SOCKET] Login realizado com sucesso!")
            
            # 3. Faz Subscribe (SQT) em todos os ativos da lista
            for ativo in LISTA_ATIVOS:
                cmd = f"SQT {ativo}\r\n"
                sock.sendall(cmd.encode('utf-8'))
                print(f"[CEDRO] Assinado: {ativo}")
                time.sleep(0.1) # Pausa mínima para não afogar o TCP

            print("\n[LISTENER] Escutando cotações em tempo real... (Pressione Ctrl+C para parar)\n")
            
            # 4. Loop Infinito escutando o Feed
            buffer = ""
            while True:
                dados = sock.recv(16384).decode('utf-8', errors='ignore')
                if not dados:
                    raise ConnectionError("Servidor encerrou a conexão de streaming.")
                
                buffer += dados
                
                # O delimitador oficial do Push da Cedro é "!"
                while "!" in buffer:
                    mensagem, buffer = buffer.split("!", 1)
                    mensagem = mensagem.strip()
                    
                    if mensagem.startswith("T:"):
                        process_sqt_message(mensagem)
                    elif mensagem.startswith("E:"):
                        print(f"[CEDRO ERRO] {mensagem}")

        except Exception as e:
            print(f"[ERRO REDE] A conexão caiu: {e}")
            print("[SISTEMA] Tentando reconectar em 5 segundos...")
            try:
                sock.close()
            except: pass
            time.sleep(5)

if __name__ == "__main__":
    main()