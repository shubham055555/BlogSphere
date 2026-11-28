from pathlib import Path
import secrets
p=Path(__file__).resolve().parents[1]/'.env'
if not p.exists(): p.write_text('POSTGRES_PASSWORD='+secrets.token_hex(24)+'\nSECRET_KEY='+secrets.token_hex(32)+'\n')
print('Environment ready; existing credentials preserved.')
