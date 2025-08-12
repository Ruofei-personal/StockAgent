
# -*- coding: utf-8 -*-
"""通知模块：邮件与阿里云短信"""
import json, smtplib
from email.mime.text import MIMEText
from email.header import Header
from src.utils.config import config

def send_email(subject: str, body: str) -> bool:
    """发送邮件通知"""
    if not (config.SMTP_HOST and config.SMTP_PORT and config.SMTP_USER and 
            config.SMTP_PASS and config.EMAIL_FROM and config.EMAIL_TO):
        print("[email] 配置缺失，跳过发送")
        return False
    
    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = Header(subject, "utf-8")
        msg["From"] = config.EMAIL_FROM
        msg["To"] = ", ".join(config.EMAIL_TO)
        
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as s:
            s.starttls()
            s.login(config.SMTP_USER, config.SMTP_PASS)
            s.sendmail(config.EMAIL_FROM, config.EMAIL_TO, msg.as_string())
        
        print("[email] 发送成功")
        return True
        
    except Exception as e:
        print(f"[email] 发送失败: {e}")
        return False

def send_aliyun_sms(message: str) -> bool:
    """发送阿里云短信通知"""
    if not (config.ALIYUN_ACCESS_KEY_ID and config.ALIYUN_ACCESS_KEY_SECRET and 
            config.ALIYUN_SMS_SIGN_NAME and config.ALIYUN_SMS_TEMPLATE_CODE and 
            config.ALIYUN_SMS_PHONE_NUMBERS):
        print("[sms] 配置缺失，跳过发送")
        return False
    
    try:
        from alibabacloud_tea_openapi import models as open_api_models
        from alibabacloud_dysmsapi20170525.client import Client as DysmsapiClient
        from alibabacloud_dysmsapi20170525 import models as dysmsapi_models
        
        cfg = open_api_models.Config(
            access_key_id=config.ALIYUN_ACCESS_KEY_ID, 
            access_key_secret=config.ALIYUN_ACCESS_KEY_SECRET
        )
        cfg.endpoint = "dysmsapi.aliyuncs.com"
        client = DysmsapiClient(cfg)
        
        ok = True
        for phone in config.ALIYUN_SMS_PHONE_NUMBERS:
            params = {"msg": message[:380]}
            req = dysmsapi_models.SendSmsRequest(
                phone_numbers=phone,
                sign_name=config.ALIYUN_SMS_SIGN_NAME,
                template_code=config.ALIYUN_SMS_TEMPLATE_CODE,
                template_param=json.dumps(params, ensure_ascii=False),
            )
            resp = client.send_sms(req)
            
            if resp.body.code != "OK":
                ok = False
                print(f"[sms] 发送失败 {phone}: {resp.body.code} {resp.body.message}")
            else:
                print(f"[sms] 发送成功 {phone}")
        
        return ok
        
    except Exception as e:
        print("[sms] 错误:", e)
        return False
