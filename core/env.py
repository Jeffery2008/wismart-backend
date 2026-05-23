import dotenv as Silian_dotenv
import os as Silian_os
Silian_dotenv.load_dotenv()
Silian_database_url = Silian_os.getenv('DATABASE_URL') or ''
Silian_smtp_server = Silian_os.getenv('SMTP_SERVER') or ''
Silian_smtp_email = Silian_os.getenv('SMTP_EMAIL') or ''
Silian_smtp_password = Silian_os.getenv('SMTP_PASSWORD') or ''
Silian_cloudflare_secret = Silian_os.getenv('CLOUDFLARE_SECRET')
Silian_cos_bucket = Silian_os.getenv('COS_BUCKET')
Silian_cos_region = Silian_os.getenv('COS_REGION')
Silian_cos_secret_id = Silian_os.getenv('COS_SECRET_ID')
Silian_cos_secret_key = Silian_os.getenv('COS_SECRET_KEY')
