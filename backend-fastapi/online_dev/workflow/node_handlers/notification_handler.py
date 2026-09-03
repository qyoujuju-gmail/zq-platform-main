"""消息通知处理器：发送站内/钉钉通知，不阻塞流程"""
from typing import Any, Dict, Optional
from online_dev.workflow.node_handlers import BaseNodeHandler


class NotificationHandler(BaseNodeHandler):
    node_type = "notification"

    async def execute(self, db, instance, node, context):
        """
        P1-5.1: 渠道默认 ["site"]（站内消息），用户可在 config.channels 中选择：
        "site" / "email" / "dingtalk" / "feishu" / "wechat" / "sms" / "chat" / "dingtalk_todo"
        """
        config = node.get("config", {})
        template = config.get("template", "")
        targets = config.get("targets", [])
        channels = config.get("channels", ["site"])

        if targets and template:
            try:
                from core.message.service import NotifyService
                message = template.replace("{title}", instance.title or "").replace(
                    "{initiator}", instance.initiator_name or ""
                )
                await NotifyService.send(
                    db=db, recipient_ids=targets,
                    title=f"[工作流] {instance.title}",
                    content=message, channels=channels,
                    msg_type="workflow",
                    link_type="workflow_instance", link_id=instance.id,
                )
            except Exception as e:
                import logging
                logging.warning(f"NotificationHandler 发送失败: {e}")
        return None  # 不阻塞，直接推进
