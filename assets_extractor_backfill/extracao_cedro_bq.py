import socket
import time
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

# # Lista de ativos Forex fornecida com sufixo .7 (Código de Mercado Forex na Cedro)
# LISTA_ATIVOS = [
#     "AUDCAD.7", "AUDCHF.7", "AUDJPY.7", "AUDNZD.7", "AUDUSD.7", "CADJPY.7", "CADUSD.7", 
#     "CHFJPY.7", "CHFUSD.7", "EURAUD.7", "EURCAD.7", "EURCHF.7", "EURGBP.7", "EURJPY.7", 
#     "EURNZD.7", "EURUSD.7", "GBPAUD.7", "GBPCAD.7", "GBPCHF.7", "GBPJPY.7", "GBPNZD.7", 
#     "GBPUSD.7", "JPYUSD.7", "NZDJPY.7", "NZDUSD.7", "USDCAD.7", "USDCHF.7", "USDJPY.7"
# ]
LISTA_ATIVOS = [
"PRIO3", "BBAS3", "BBDC4", "OIBR3"
]

BQ_PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
BQ_DATASET = os.getenv("CEDRO_DATASET")
BQ_TABLE = os.getenv("CEDRO_TABLE")
TABLE_ID = f"{BQ_PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}"

# Configurações de chunking
DIAS_POR_CHUNK = 5
DIAS_TOTAIS = 365

# ================= FUNÇÕES AUXILIARES =================
def format_cedro_date(dt):
    """Formata data para o padrão Cedro: YYYYMMDDHHMM"""
    return dt.strftime("%Y%m%d%H%M")

def parse_cedro_to_bq_datetime(cedro_dt_str):
    """Converte '202308011000' para '2023-08-01T10:00:00'"""
    try:
        dt = datetime.strptime(cedro_dt_str, "%Y%m%d%H%M")
        return dt.strftime("%Y-%m-%dT%H:%M:00")
    except:
        return None

def connect_and_login():
    """Cria o socket, conecta e faz a autenticação."""
    print(f"\n[SISTEMA] Conectando em {CEDRO_HOST}:{CEDRO_PORT}...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(30.0) # Timeout generoso para chunks longos
    sock.connect((CEDRO_HOST, CEDRO_PORT))
    
    sock.sendall(b"\r\n") # Wake up
    
    def read_until(keyword):
        buffer = ""
        while keyword not in buffer:
            chunk = sock.recv(1024).decode('utf-8', errors='ignore')
            if not chunk:
                raise ConnectionError("Conexão fechada pelo servidor durante o login.")
            buffer += chunk
        return buffer

    read_until("Username:")
    sock.sendall(f"{CEDRO_USER}\r\n".encode('utf-8'))
    
    read_until("Password:")
    sock.sendall(f"{CEDRO_PASS}\r\n".encode('utf-8'))
    
    read_until("You are connected")
    print("[SISTEMA] Login realizado com sucesso!")
    return sock

def insert_to_bq(bq_client, rows, table_id):
    """Insere dados no BigQuery de forma loteada para evitar erro 413 Entity Too Large"""
    if not rows:
        return
        
    chunk_size = 5000 # Tamanho seguro para payload JSON no BQ
    for i in range(0, len(rows), chunk_size):
        lote = rows[i:i + chunk_size]
        print(f"[BQ] Enviando lote de {len(lote)} registros para o BQ...")
        errors = bq_client.insert_rows_json(table_id, lote)
        if errors:
            print(f"[ERRO BQ] Erros na inserção: {errors}")
        else:
            print("[BQ] Lote inserido com sucesso!")

# ================= SCRIPT PRINCIPAL =================
def main():
    print(f"Iniciando captura histórica de {DIAS_TOTAIS} dias para {len(LISTA_ATIVOS)} ativos...")
    
    agora = datetime.now()
    data_final_geral = agora
    data_inicial_geral = agora - timedelta(days=DIAS_TOTAIS)
    
    # Criar a lista de períodos (chunks de X dias)
    periodos = []
    data_atual = data_inicial_geral
    while data_atual < data_final_geral:
        prox_data = min(data_atual + timedelta(days=DIAS_POR_CHUNK), data_final_geral)
        periodos.append((data_atual, prox_data))
        data_atual = prox_data
        
    print(f"[SISTEMA] O período de 1 ano foi dividido em {len(periodos)} blocos de {DIAS_POR_CHUNK} dias.")
    
    bq_client = bigquery.Client()
    sock = None
    
    # Loop Externo: Por Ativo
    for symbol in LISTA_ATIVOS:
        print(f"\n\n#######################################################")
        print(f"🚀 INICIANDO ATIVO: {symbol}")
        print(f"#######################################################")
        
        # Loop Interno: Por Bloco de Tempo
        for indice, (inicio, fim) in enumerate(periodos):
            dt_inicio = format_cedro_date(inicio)
            dt_fim = format_cedro_date(fim)
            # ID Único numérico para a requisição
            id_req = str(indice + 1)
            
            print(f"\n--- {symbol} | Bloco {indice+1}/{len(periodos)} ({inicio.strftime('%Y-%m-%d')} a {fim.strftime('%Y-%m-%d')}) ---")
            
            sucesso = False
            tentativas = 0
            
            while not sucesso and tentativas < 3:
                try:
                    # Se não tem socket ativo, conecta
                    if sock is None:
                        sock = connect_and_login()
                        
                    cmd = f"GCH {symbol} H {id_req} 1 {dt_inicio} {dt_fim}\r\n"
                    print(f"[CEDRO] Solicitando {symbol}...")
                    sock.sendall(cmd.encode('utf-8'))
                    
                    linhas_processadas = []
                    buffer = ""
                    finalizou = False
                    
                    # Leitura contínua dos dados
                    while not finalizou:
                        dados = sock.recv(16384).decode('utf-8', errors='ignore')
                        if not dados:
                            raise ConnectionError("O servidor encerrou a conexão no meio do recebimento.")
                        
                        buffer += dados
                        
                        while "\n" in buffer:
                            linha, buffer = buffer.split("\n", 1)
                            linha = linha.replace("!", "").strip()
                            
                            if not linha:
                                continue
                            
                            # Tratamento de mensagens de Erro da Cedro
                            if linha.startswith("E:"):
                                print(f"[CEDRO REJEITOU] O servidor retornou um erro: {linha}")
                                raise ValueError(f"Erro da API Cedro: {linha}")
                            
                            if linha.startswith(f"H:{symbol}:{id_req}:"):
                                partes = linha.split(":")
                                
                                # Verifica fim do fluxo do bloco (Mensagem com E no índice 3)
                                if len(partes) > 3 and partes[3] == "E":
                                    print(f"[CEDRO] Fim do bloco recebido. Total de candles extraídos: {len(linhas_processadas)}")
                                    finalizou = True
                                    break
                                
                                # Faz o parse seguindo o novo DDL do BigQuery
                                if len(partes) >= 12:
                                    try:
                                        registro = {
                                            "symbol": symbol,
                                            "close_price": float(partes[3]),
                                            "open_price": float(partes[4]),
                                            "high": float(partes[5]),
                                            "low": float(partes[6]),
                                            "previous_close": float(partes[7]) if partes[7] else None,
                                            "trades_count": int(partes[8]),
                                            "volume_quantity": int(partes[9]),
                                            "volume_financial": float(partes[10]),
                                            "ts": parse_cedro_to_bq_datetime(partes[11]),
                                            "is_after_market": int(partes[12]) if len(partes) > 12 else 0
                                        }
                                        if registro["ts"]:
                                            linhas_processadas.append(registro)
                                    except Exception as e:
                                        pass # Ignora linhas mal formatadas
                    
                    # Se chegou aqui, finalizou o while de leitura sem exception!
                    insert_to_bq(bq_client, linhas_processadas, TABLE_ID)
                    sucesso = True
                    
                    # Respiro entre as requisições para não dar "Flood" no servidor da Cedro
                    print("[SISTEMA] Pausa de 1 segundo antes do próximo bloco...")
                    time.sleep(1)
                    
                except Exception as e:
                    print(f"[ERRO] Falha durante a extração de {symbol}: {e}")
                    
                    # Se for um erro de "Objeto não encontrado" (E:2) ou Permissão (E:19), abortamos esse ativo na hora
                    # A string exata recebida é "E:2:GCH:EURUSD:1"
                    if "E:2:" in str(e) or "E:19:" in str(e) or "E:2" in str(e):
                        print(f"[CEDRO] Ativo {symbol} não existe ou não está liberado no seu usuário. Pulando...")
                        sucesso = False
                        break # Quebra o while de tentativas
                        
                    print(f"[SISTEMA] Tentando reconectar (Tentativa {tentativas + 1}/3)...")
                    # Mata o socket quebrado
                    if sock:
                        try:
                            sock.close()
                        except:
                            pass
                    sock = None # Força reconexão na próxima volta do loop
                    tentativas += 1
                    time.sleep(5) # Aguarda antes de tentar novamente
                    
            # Fim do While de tentativas
            if not sucesso:
                print(f"[ERRO FATAL] Falha definitiva no Bloco {indice+1} de {symbol}. Pulando para o próximo ativo.")
                break
        
        # Opcional: fechar e abrir conexão a cada ativo para limpar o buffer do servidor
        if sock:
            sock.close()
            sock = None
        print(f"\n✅ FINALIZADO ATIVO: {symbol}")
        time.sleep(3)

    print("\n[SISTEMA] Extração completa de todos os ativos finalizada.")

if __name__ == "__main__":
    main()
