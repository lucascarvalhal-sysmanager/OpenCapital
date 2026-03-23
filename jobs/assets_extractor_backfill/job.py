"""
Backfill V2 — Extrator histórico multi-servidor Cedro → BigQuery
Suporta B3 (cd302/ports-socket) e Forex/Moedas (datafeed1/ports-socket02)
Tabela destino: market_candles_1m_v2
"""
import socket
import time
from datetime import datetime, timedelta
from google.cloud import bigquery
from dotenv import load_dotenv
import os

load_dotenv()

# ================= CONFIGURAÇÕES =================
BQ_PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
BQ_DATASET = os.getenv("CEDRO_DATASET")
BQ_TABLE = os.getenv("CEDRO_TABLE")
TABLE_ID = f"{BQ_PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}"

DIAS_POR_CHUNK = 1
DIAS_TOTAIS = 1

# ================= SERVIDORES E ATIVOS =================
SERVIDORES = [
    {
        "nome": "B3 (Ações, Futuros, ETFs, Índices)",
        "host": os.getenv("CEDRO_B3_HOST", "cd302.cedrotech.com"),
        "port": 81,
        "user": os.getenv("CEDRO_B3_USER"),
        "pass": os.getenv("CEDRO_B3_PASS"),
        "ativos": [
            # Ações BOV
            "PETR4", "PETR3", "VALE3", "ITUB4", "BBDC4", "BBAS3", "ABEV3", "WEGE3",
            "RENT3", "SUZB3", "GGBR4", "CSNA3", "CMIN3", "BPAC11", "B3SA3", "ITSA4",
            "VIVT3", "LREN3", "HAPV3", "RDOR3", "PRIO3", "RADL3", "RAIL3", "TOTS3",
            "SBSP3", "CPLE6", "CMIG4", "TAEE11", "UGPA3", "KLBN11", "SANB11", "FLRY3",
            "MULT3", "MRFG3", "CYRE3", "MRVE3", "BEEF3", "AZUL4", "COGN3", "MGLU3",
            "OIBR3", "IRBR3", "GOAU4", "USIM5", "GOLL4", "BRFS3", "YDUQ3", "HYPE3",
            "DXCO3", "BBSE3", "VBBR3", "LWSA3", "SMTO3", "SLCE3", "BRAP4", "CPFE3",
            "ALOS3", "CSAN3", "TIMS3", "PETZ3", "RECV3", "AURE3", "BRKM5", "MOVI3",
            "ALPA4", "IGTI11", "RAIZ4", "ASAI3", "MBRF3",
            # Futuros BM&F
            "WINJ26", "WINM26", "DOLJ26", "DOLK26", "WDOJ26", "WDOK26", "WDOM26",
            # Índices
            "IBOV", "IFIX", "SMLL", "IDIV",
            # ETFs
            "BOVA11", "SMAL11", "IVVB11", "HASH11",
        ]
    },
    {
        "nome": "Forex e Moedas",
        "host": os.getenv("CEDRO_FX_HOST", "datafeed1.cedrotech.com"),
        "port": 81,
        "user": os.getenv("CEDRO_FX_USER"),
        "pass": os.getenv("CEDRO_FX_PASS"),
        "ativos": [
            # Forex (sem sufixo .7 — validado no datafeed1)
            "AUDCAD", "AUDCHF", "AUDJPY", "AUDNZD", "AUDUSD", "CADJPY", "CADUSD",
            "CHFJPY", "CHFUSD", "EURAUD", "EURCAD", "EURCHF", "EURGBP", "EURJPY",
            "EURNZD", "EURUSD", "GBPAUD", "GBPCAD", "GBPCHF", "GBPJPY", "GBPNZD",
            "GBPUSD", "JPYUSD", "NZDJPY", "NZDUSD", "USDCAD", "USDCHF", "USDJPY",
            # Moedas
            "DOLCM", "EURCM", "GBPCM", "USD", "GBP", "JPY", "CHF", "AUD", "CAD",
            "NZD", "CNY", "MXN", "ARS", "ZAR",
        ]
    },
]

# ================= FUNÇÕES AUXILIARES =================
def format_cedro_date(dt):
    return dt.strftime("%Y%m%d%H%M")

def parse_cedro_to_bq_datetime(cedro_dt_str):
    try:
        dt = datetime.strptime(cedro_dt_str, "%Y%m%d%H%M")
        return dt.strftime("%Y-%m-%dT%H:%M:00")
    except:
        return None

def connect_and_login(host, port, user, passwd):
    print(f"\n[SISTEMA] Conectando em {host}:{port}...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(30.0)
    sock.connect((host, port))
    sock.sendall(b"\r\n")

    def read_until(keyword):
        buffer = ""
        while keyword not in buffer:
            chunk = sock.recv(1024).decode('utf-8', errors='ignore')
            if not chunk:
                raise ConnectionError("Conexão fechada pelo servidor durante o login.")
            buffer += chunk
        return buffer

    read_until("Username:")
    sock.sendall(f"{user}\r\n".encode('utf-8'))
    read_until("Password:")
    sock.sendall(f"{passwd}\r\n".encode('utf-8'))
    read_until("You are connected")
    print("[SISTEMA] Login realizado com sucesso!")
    return sock

def insert_to_bq(bq_client, rows, table_id):
    if not rows:
        return
    chunk_size = 5000
    for i in range(0, len(rows), chunk_size):
        lote = rows[i:i + chunk_size]
        print(f"[BQ] Enviando lote de {len(lote)} registros para o BQ...")
        errors = bq_client.insert_rows_json(table_id, lote)
        if errors:
            print(f"[ERRO BQ] Erros na inserção: {errors}")
        else:
            print("[BQ] Lote inserido com sucesso!")

def extrair_ativos(servidor_config, periodos, bq_client):
    """Extrai dados históricos de todos os ativos de um servidor."""
    host = servidor_config["host"]
    port = servidor_config["port"]
    user = servidor_config["user"]
    passwd = servidor_config["pass"]
    ativos = servidor_config["ativos"]

    print(f"\n{'='*60}")
    print(f"SERVIDOR: {servidor_config['nome']}")
    print(f"HOST: {host} | USER: {user}")
    print(f"ATIVOS: {len(ativos)}")
    print(f"{'='*60}")

    sock = None
    ativos_ok = 0
    ativos_erro = 0

    for symbol in ativos:
        print(f"\n\n#######################################################")
        print(f"INICIANDO ATIVO: {symbol} ({ativos_ok + ativos_erro + 1}/{len(ativos)})")
        print(f"#######################################################")

        ativo_sucesso = True

        for indice, (inicio, fim) in enumerate(periodos):
            dt_inicio = format_cedro_date(inicio)
            dt_fim = format_cedro_date(fim)
            id_req = str(indice + 1)

            print(f"\n--- {symbol} | Bloco {indice+1}/{len(periodos)} ({inicio.strftime('%Y-%m-%d')} a {fim.strftime('%Y-%m-%d')}) ---")

            sucesso = False
            tentativas = 0

            while not sucesso and tentativas < 3:
                try:
                    if sock is None:
                        sock = connect_and_login(host, port, user, passwd)

                    cmd = f"GCH {symbol} H {id_req} 1 {dt_inicio} {dt_fim}\r\n"
                    print(f"[CEDRO] Solicitando {symbol}...")
                    sock.sendall(cmd.encode('utf-8'))

                    linhas_processadas = []
                    buffer = ""
                    finalizou = False

                    while not finalizou:
                        dados = sock.recv(16384).decode('utf-8', errors='ignore')
                        if not dados:
                            raise ConnectionError("O servidor encerrou a conexão no meio do recebimento.")

                        buffer += dados

                        while "\n" in buffer:
                            linha, buffer = buffer.split("\n", 1)
                            linha = linha.replace("!", "").strip()

                            if not linha or linha == "SYN":
                                continue

                            if linha.startswith("E:"):
                                print(f"[CEDRO REJEITOU] {linha}")
                                raise ValueError(f"Erro da API Cedro: {linha}")

                            if linha.startswith(f"H:{symbol}:{id_req}:"):
                                partes = linha.split(":")

                                if len(partes) > 3 and partes[3] == "E":
                                    print(f"[CEDRO] Fim do bloco. Candles extraídos: {len(linhas_processadas)}")
                                    finalizou = True
                                    break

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
                                    except:
                                        pass

                    insert_to_bq(bq_client, linhas_processadas, TABLE_ID)
                    sucesso = True
                    time.sleep(1)

                except Exception as e:
                    print(f"[ERRO] Falha durante a extração de {symbol}: {e}")

                    if "E:2:" in str(e) or "E:19:" in str(e) or "E:2" in str(e):
                        print(f"[CEDRO] Ativo {symbol} não existe ou não está liberado. Pulando...")
                        sucesso = False
                        break

                    print(f"[SISTEMA] Tentando reconectar (Tentativa {tentativas + 1}/3)...")
                    if sock:
                        try:
                            sock.close()
                        except:
                            pass
                    sock = None
                    tentativas += 1
                    time.sleep(5)

            if not sucesso:
                print(f"[ERRO FATAL] Falha definitiva no Bloco {indice+1} de {symbol}. Pulando ativo.")
                ativo_sucesso = False
                break

        if sock:
            sock.close()
            sock = None

        if ativo_sucesso:
            ativos_ok += 1
            print(f"\nFINALIZADO ATIVO: {symbol}")
        else:
            ativos_erro += 1
            print(f"\nFALHA NO ATIVO: {symbol}")

        time.sleep(3)

    return ativos_ok, ativos_erro

# ================= SCRIPT PRINCIPAL =================
def main():
    total_ativos = sum(len(s["ativos"]) for s in SERVIDORES)
    print(f"Backfill V2 — {total_ativos} ativos | {DIAS_TOTAIS} dias | Tabela: {TABLE_ID}")

    agora = datetime.now()
    data_final_geral = agora
    data_inicial_geral = agora - timedelta(days=DIAS_TOTAIS)

    periodos = []
    data_atual = data_inicial_geral
    while data_atual < data_final_geral:
        prox_data = min(data_atual + timedelta(days=DIAS_POR_CHUNK), data_final_geral)
        periodos.append((data_atual, prox_data))
        data_atual = prox_data

    print(f"[SISTEMA] Período dividido em {len(periodos)} blocos de {DIAS_POR_CHUNK} dias.")

    bq_client = bigquery.Client()

    total_ok = 0
    total_erro = 0

    for servidor in SERVIDORES:
        ok, erro = extrair_ativos(servidor, periodos, bq_client)
        total_ok += ok
        total_erro += erro

    print(f"\n{'='*60}")
    print(f"BACKFILL V2 FINALIZADO")
    print(f"Sucesso: {total_ok} | Falha: {total_erro} | Total: {total_ok + total_erro}")
    print(f"Tabela: {TABLE_ID}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
