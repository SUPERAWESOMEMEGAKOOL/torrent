# Torrent

**Walk around the rush.** A walking route from Mapletree Business City (70 Pasir Panjang Rd) to Labrador Park MRT that avoids the crowd. The crowd is a live Bluetooth people count from a laptop in the event hall.

Privacy: Torrent sends counts only. It never stores device addresses or names, and it uses no cameras.

## Run locally

```zsh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then put your own values in .env
```

## License

MIT - see [LICENSE](LICENSE).
