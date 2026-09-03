"""邮件处理器：发送邮件通知，不阻塞流程"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler


class EmailHandler(BaseNodeHandler):
    node_type = "email"

    async def execute(self, db, instance, node, context):
        config = node.get("config", {})
        subject = config.get("subject", "")
        body = config.get("body", "")
        targets = config.get("targets", [])

        if targets:
            try:
                from app.email import EmailSender
                from core.user.model import User
                from sqlalchemy import select
                # 批量查询收件人邮箱
                result = await db.execute(
                    select(User.id, User.email).where(
                        User.id.in_(targets),
                        User.email.isnot(None), User.email != "",
                    )
                )
                user_emails = [row[1] for row in result.all()]
                if user_emails:
                    final_subject = subject.replace("{title}", instance.title or "")
                    final_body = body.replace("{title}", instance.title or "").replace(
                        "{initiator}", instance.initiator_name or ""
                    )
                    html = EmailSender.build_notification_html(final_subject, final_body)
                    await EmailSender.send_batch(user_emails, final_subject, html, html=True)
            except Exception as e:
                import logging
                logging.warning(f"EmailHandler 发送失败: {e}")
        return None
