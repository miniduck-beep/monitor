import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from app.config import settings
import logging

logger = logging.getLogger(__name__)


async def send_email(to_email: str, subject: str, html_body: str):
    """Base function to send email"""
    
    if not settings.SMTP_HOST or not settings.SMTP_USER:
        logger.warning(f"SMTP not configured. Email to {to_email} logged only.")
        logger.info(f"Email subject: {subject}")
        return
    
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = settings.SMTP_USER
        msg['To'] = to_email
        
        part = MIMEText(html_body, 'html')
        msg.attach(part)
        
        # Use SSL for port 465, STARTTLS for port 587
        if settings.SMTP_PORT == 465:
            # SSL connection
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
        else:
            # STARTTLS connection (port 587)
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            
        logger.info(f"Email sent to {to_email}")
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")


async def send_verification_email(email: str, token: str):
    """Send verification email to user"""
    
    verification_link = f"http://100.121.222.76:8088/pages/verify.html?token={token}"
    logger.info(f"Verification link for {email}: {verification_link}")
    
    subject = 'Подтвердите email - Uptime Nexus'
    
    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
          <h2 style="color: #4F46E5;">⚡ Uptime Nexus</h2>
          <p>Здравствуйте!</p>
          <p>Спасибо за регистрацию в Uptime Nexus. Пожалуйста, подтвердите ваш email адрес:</p>
          <p style="text-align: center; margin: 30px 0;">
            <a href="{verification_link}" 
               style="background: #4F46E5; color: white; padding: 12px 30px; 
                      text-decoration: none; border-radius: 5px; display: inline-block;">
              Подтвердить Email
            </a>
          </p>
          <p>Или скопируйте эту ссылку в браузер:</p>
          <p style="color: #666; font-size: 12px; word-break: break-all;">{verification_link}</p>
          <p style="color: #999; font-size: 12px; margin-top: 30px;">
            Если вы не регистрировались в Uptime Nexus, просто проигнорируйте это письмо.
          </p>
        </div>
      </body>
    </html>
    """
    
    await send_email(email, subject, html)
    return verification_link


async def send_monitor_alert(to_email: str, monitor_name: str, status: str, target: str, details: str = ""):
    """Send alert when monitor status changes"""
    
    if status == "down":
        emoji = "🔴"
        title = "Service Down"
        color = "#EF4444"
    elif status == "warning":
        emoji = "⚠️"
        title = "Service Warning (Redirect)"
        color = "#F59E0B"
    else:
        emoji = "✅"
        title = "Service Recovered"
        color = "#10B981"
    
    subject = f"{emoji} Monitor Alert: {monitor_name}"
    
    body = f"""
    <html>
        <body style="font-family: Arial, sans-serif;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #4F46E5;">⚡ Uptime Nexus</h2>
                <div style="background: {color}; color: white; padding: 20px; border-radius: 5px; margin: 20px 0;">
                    <h3 style="margin: 0;">{emoji} {title}</h3>
                    <p style="margin: 10px 0 0 0;"><strong>{monitor_name}</strong></p>
                </div>
                <p><strong>Target:</strong> {target}</p>
                <p><strong>Status:</strong> {status.upper()}</p>
                {f'<p><strong>Details:</strong> {details}</p>' if details else ''}
                <p><strong>Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
                <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                <p style="color: #666; font-size: 14px;">
                    <a href="http://100.121.222.76:8088/pages/dashboard.html" 
                       style="color: #4F46E5; text-decoration: none;">View Dashboard →</a>
                </p>
            </div>
        </body>
    </html>
    """
    
    logger.info(f"Alert for {to_email}: {monitor_name} is {status} - {details}")
    await send_email(to_email, subject, body)
