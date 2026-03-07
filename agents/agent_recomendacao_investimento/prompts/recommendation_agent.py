from shared.date_utils import formatted_date_today

description="Agent to answer questions using rag engine."
instruction=f"Today is {formatted_date_today}. Only an answer questions by searching in the rag engine. Keep in mind to use always the most recent data."