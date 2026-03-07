CREATE TABLE `seu-projeto.seu_dataset.market_candles_1m` (
  symbol STRING NOT NULL OPTIONS(description="Ticker symbol of the asset (e.g., PETR4, VALE3)"),
  ts DATETIME NOT NULL OPTIONS(description="Date and time of the candle in local market time"),
  open_price FLOAT64 OPTIONS(description="Opening price of the asset within the 1-minute period"),
  high FLOAT64 OPTIONS(description="Highest price reached within the 1-minute period"),
  low FLOAT64 OPTIONS(description="Lowest price reached within the 1-minute period"),
  close_price FLOAT64 OPTIONS(description="Closing/Last price of the asset within the 1-minute period"),
  previous_close FLOAT64 OPTIONS(description="Closing price of the previous period"),
  trades_count INT64 OPTIONS(description="Number of individual trades executed within the period"),
  volume_quantity INT64 OPTIONS(description="Total number of shares/contracts traded within the period"),
  volume_financial FLOAT64 OPTIONS(description="Total financial volume traded (Price x Quantity) within the period"),
  is_after_market INT64 OPTIONS(description="Indicates if the trade occurred in the after-market session (1 = Yes, 0 = No)")
)
PARTITION BY DATE(timestamp)
CLUSTER BY symbol;