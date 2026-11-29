"""Dịch vụ phụ `khoa` (compose.vai-may.yml): giữ cho /run/hue-khoa/bedrock.json luôn là khoá tạm CÒN HẠN của vai gắn vào máy EC2.

Chỉ dùng thư viện chuẩn. Biến: HUE_IMDS (địa chỉ gốc, mặc định của AWS) · HUE_KHOA_DICH (file đích) · HUE_KHOA_NGHI (giây giữa hai lần, mặc định 60).
"""
import json
import os
import sys
import time
import urllib.request

IMDS = os.getenv("HUE_IMDS", "http://169.254.169.254")
DICH = os.getenv("HUE_KHOA_DICH", "/run/hue-khoa/bedrock.json")
NGHI = int(os.getenv("HUE_KHOA_NGHI", "60"))
NGHI_KHI_LOI = 15


def goi(duong: str, method: str = "GET", headers: dict | None = None) -> str:
    yeu_cau = urllib.request.Request(IMDS + duong, method=method, headers=headers or {})
    with urllib.request.urlopen(yeu_cau, timeout=5) as tra:
        return tra.read().decode()


def lay_khoa() -> dict:
    the = {"X-aws-ec2-metadata-token": goi("/latest/api/token", "PUT", {"X-aws-ec2-metadata-token-ttl-seconds": "300"})}
    vai = goi("/latest/meta-data/iam/security-credentials/", headers=the).split()[0]
    return json.loads(goi(f"/latest/meta-data/iam/security-credentials/{vai}", headers=the))


def ghi(khoa: dict) -> None:
    if khoa.get("Code") != "Success":
        raise ValueError("dịch vụ thông tin máy chưa trả khoá dùng được")
    cho_app = {"accessKeyId": khoa["AccessKeyId"], "secretAccessKey": khoa["SecretAccessKey"], "sessionToken": khoa["Token"]}
    tam = DICH + ".tam"
    with os.fdopen(os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(cho_app, f)
    os.replace(tam, DICH)


def main() -> None:
    while True:
        try:
            khoa = lay_khoa()
            ghi(khoa)
            print(f"đã ghi khoá tạm của vai, hết hạn {khoa.get('Expiration')}", flush=True)
            nghi = NGHI
        except Exception as loi:
            print(f"CHƯA lấy được khoá tạm của vai: {type(loi).__name__}", file=sys.stderr, flush=True)
            nghi = NGHI_KHI_LOI
        time.sleep(nghi)


if __name__ == "__main__":
    main()
