from core.env import *
from typing import Any as Silian_Any
from sts.sts import Sts as Silian_Sts
from qcloud_cos import CosS3Client as Silian_CosS3Client
from datetime import datetime as Silian_datetime
import httpx as Silian_httpx
import random as Silian_random

def verify_turnstile_token(Silian_token: str) -> bool:
    try:
        with Silian_httpx.Client() as Silian_client:
            Silian_response = Silian_client.post('https://challenges.cloudflare.com/turnstile/v0/siteverify', json={'secret': Silian_cloudflare_secret, 'response': Silian_token})
            Silian_data = Silian_response.json()
            if Silian_data['success']:
                return True
            else:
                return False
    except Exception:
        return False

def get_temp_cos_security_token(Silian_ext: str) -> dict[str, Silian_Any] | None:

    def generate_cos_key(Silian_ext: str) -> str:
        Silian_today = Silian_datetime.now().strftime('%Y%m%d')
        Silian_random_number = f'{Silian_random.randint(0, 999999):06d}'
        Silian_file_name = f'{Silian_today}_{Silian_random_number}{(Silian_ext if Silian_ext else '')}'
        return f'file/{Silian_today}/{Silian_file_name}'
    Silian_key = generate_cos_key(Silian_ext)
    Silian_resource = f"qcs::cos:{Silian_cos_region}:uid/{str(Silian_cos_bucket).split('-')[1]}:{Silian_cos_bucket}/{Silian_key}"
    Silian_credential_option = {'duration_seconds': 180, 'secret_id': Silian_cos_secret_id, 'secret_key': Silian_cos_secret_key, 'bucket': Silian_cos_bucket, 'region': Silian_cos_region, 'policy': {'version': '2.0', 'statement': [{'action': ['name/cos:PutObject', 'name/cos:InitiateMultipartUpload', 'name/cos:ListMultipartUploads', 'name/cos:ListParts', 'name/cos:UploadPart', 'name/cos:CompleteMultipartUpload'], 'effect': 'allow', 'resource': [Silian_resource], 'condition': {'string_like': {'cos:content-type': 'image/*'}, 'numeric_less_than_equal': {'cos:content-length': 5 * 1024 * 1024}}}]}}
    try:
        Silian_sts = Silian_Sts(Silian_credential_option)
        Silian_response: dict[str, Silian_Any] = Silian_sts.get_credential()
        return {'key': Silian_key, **Silian_response}
    except Exception:
        return None

def get_presigned_url(Silian_key: str, Silian_cos_client: Silian_CosS3Client) -> str | None:
    Silian_url = Silian_cos_client.get_presigned_download_url(Bucket=Silian_cos_bucket, Key=Silian_key, Expired=120)
    return Silian_url
