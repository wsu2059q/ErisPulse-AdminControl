import time
from typing import Dict, List, Optional


class AdminTemplates:

    STATUS_COLORS = {
        "running": "rgba(76, 175, 80, 0.2)",
        "loaded": "rgba(76, 175, 80, 0.2)",
        "stopped": "rgba(158, 158, 158, 0.2)",
        "disabled": "rgba(158, 158, 158, 0.2)",
        "unloaded": "rgba(158, 158, 158, 0.2)",
        "enabled": "rgba(33, 150, 243, 0.2)",
        "error": "rgba(244, 67, 54, 0.2)",
    }

    @classmethod
    def _status_text(cls, status_key: str) -> str:
        _map = {
            "running": "运行中",
            "loaded": "已加载",
            "stopped": "已停止",
            "disabled": "已禁用",
            "enabled": "已启用",
            "unloaded": "未加载",
            "error": "错误",
        }
        return _map.get(status_key, status_key)

    @classmethod
    def _status_badge_html(cls, status: str) -> str:
        color = cls.STATUS_COLORS.get(status, "rgba(158,158,158,0.2)")
        text = cls._status_text(status)
        return f'<span style="display:inline-block;padding:3px 10px;border-radius:12px;font-size:12px;font-weight:600;background:{color};">{text}</span>'

    @classmethod
    def _status_badge_md(cls, status: str) -> str:
        return f"[{cls._status_text(status)}]"

    # ==================== 通用消息 ====================

    @classmethod
    def build_error(cls, title: str, message: str) -> Dict[str, str]:
        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #b71c1c; font-size: 14px; font-weight: bold; margin-bottom: 8px;">{title}</div>
    <div style="font-size: 13px;">{message}</div>
</div>"""
        markdown = f"**{title}**\n\n{message}"
        text = f"{title}\n\n{message}"
        return {"html": html, "markdown": markdown, "text": text}

    @classmethod
    def build_success(cls, message: str) -> Dict[str, str]:
        html = f"""
<div style="padding: 16px; border-radius: 8px; text-align: center;">
    <div style="color: #2e7d32; font-size: 16px; font-weight: bold; margin-bottom: 8px;">操作成功</div>
    <div style="font-size: 14px;">{message}</div>
</div>"""
        markdown = f"**操作成功**\n\n{message}"
        text = f"操作成功\n\n{message}"
        return {"html": html, "markdown": markdown, "text": text}

    @classmethod
    def build_info(cls, title: str, message: str) -> Dict[str, str]:
        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 14px; font-weight: bold; margin-bottom: 8px;">{title}</div>
    <div style="font-size: 13px;">{message}</div>
</div>"""
        markdown = f"**{title}**\n\n{message}"
        text = f"{title}\n\n{message}"
        return {"html": html, "markdown": markdown, "text": text}

    @classmethod
    def build_permission_denied(cls) -> Dict[str, str]:
        return cls.build_error("权限不足", "此命令需要管理员权限")

    @classmethod
    def build_usage_error(cls, usage: str) -> Dict[str, str]:
        return cls.build_error("参数错误", f"用法: {usage}")

    @classmethod
    def build_not_found(cls, item_type: str, name: str) -> Dict[str, str]:
        return cls.build_error("未找到", f"{item_type} '{name}' 不存在")

    @classmethod
    def build_already_status(cls, item_type: str, name: str, status: str) -> Dict[str, str]:
        return cls.build_info("状态未变", f"{item_type} '{name}' 已经是 {status} 状态")

    @classmethod
    def build_processing(cls, message: str) -> Dict[str, str]:
        html = f"""
<div style="padding: 12px; border-radius: 8px; text-align: center;">
    <div style="color: #1565c0; font-size: 14px;">{message}</div>
</div>"""
        markdown = f"{message}"
        text = f"{message}"
        return {"html": html, "markdown": markdown, "text": text}

    # ==================== 模块列表 ====================

    @classmethod
    def build_module_list(cls, modules: List[Dict], total: int) -> Dict[str, str]:
        items_html = ""
        items_md = ""
        items_text = ""

        for m in modules:
            status = m.get("status", "unknown")
            badge_html = cls._status_badge_html(status)
            badge_md = cls._status_badge_md(status)
            status_text = cls._status_text(status)

            items_html += f"""
<div style="padding: 10px; border: 1px solid #e0e0e0; border-radius: 6px; margin-bottom: 8px;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <strong style="font-size: 14px;">{m['name']}</strong>
        {badge_html}
    </div>
    <div style="font-size: 12px; color: #666;">
        版本: {m.get('version', '未知')} | 包: {m.get('package', '本地')}
    </div>
</div>"""

            items_md += f"**{m['name']}** {badge_md} (v{m.get('version', '未知')})\n"
            items_text += f"{m['name']} [{status_text}] (v{m.get('version', '未知')})\n"

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">已注册模块</div>
    <div style="padding: 8px; background: rgba(21, 101, 192, 0.1); border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 13px;">共 {total} 个已注册模块</div>
    </div>
    {items_html}
</div>"""

        markdown = f"**已注册模块** (共 {total} 个)\n\n{items_md}"
        text = f"已注册模块 (共 {total} 个)\n\n{items_text}"

        return {"html": html, "markdown": markdown, "text": text}

    # ==================== 适配器列表 ====================

    @classmethod
    def build_adapter_list(cls, adapters: List[Dict], total: int) -> Dict[str, str]:
        items_html = ""
        items_md = ""
        items_text = ""

        for a in adapters:
            status = a.get("status", "unknown")
            badge_html = cls._status_badge_html(status)
            badge_md = cls._status_badge_md(status)
            status_text = cls._status_text(status)

            bots_info = ""
            if a.get("bots"):
                bots_info = f" | 机器人: {len(a['bots'])}个"

            items_html += f"""
<div style="padding: 10px; border: 1px solid #e0e0e0; border-radius: 6px; margin-bottom: 8px;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <strong style="font-size: 14px;">{a['name']}</strong>
        {badge_html}
    </div>
    <div style="font-size: 12px; color: #666;">
        版本: {a.get('version', '未知')} | 包: {a.get('package', '本地')}{bots_info}
    </div>
</div>"""

            items_md += f"**{a['name']}** {badge_md} (v{a.get('version', '未知')}){bots_info}\n"
            items_text += f"{a['name']} [{status_text}] (v{a.get('version', '未知')}){bots_info}\n"

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">已注册适配器</div>
    <div style="padding: 8px; background: rgba(21, 101, 192, 0.1); border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 13px;">共 {total} 个已注册适配器</div>
    </div>
    {items_html}
</div>"""

        markdown = f"**已注册适配器** (共 {total} 个)\n\n{items_md}"
        text = f"已注册适配器 (共 {total} 个)\n\n{items_text}"

        return {"html": html, "markdown": markdown, "text": text}

    # ==================== 全部组件概览 ====================

    @classmethod
    def build_overview(cls, data: Dict) -> Dict[str, str]:
        modules = data.get("modules", {})
        adapters = data.get("adapters", {})
        loaded_modules = data.get("loaded_modules", [])
        enabled_adapters = data.get("enabled_adapters", [])

        mod_reg = modules.get("registered", 0)
        mod_load = modules.get("loaded", 0)
        adp_reg = adapters.get("registered", 0)
        adp_en = adapters.get("enabled", 0)

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">ErisPulse 组件概览</div>

    <div style="display: flex; gap: 10px; margin-bottom: 12px;">
        <div style="flex: 1; padding: 10px; border: 1px solid #e0e0e0; border-radius: 6px; text-align: center;">
            <div style="font-size: 20px; font-weight: bold;">{mod_reg}</div>
            <div style="font-size: 11px; color: #666;">已注册模块</div>
        </div>
        <div style="flex: 1; padding: 10px; background: rgba(76, 175, 80, 0.15); border-radius: 6px; text-align: center;">
            <div style="font-size: 20px; font-weight: bold; color: #2e7d32;">{mod_load}</div>
            <div style="font-size: 11px; color: #2e7d32;">已加载</div>
        </div>
        <div style="flex: 1; padding: 10px; border: 1px solid #e0e0e0; border-radius: 6px; text-align: center;">
            <div style="font-size: 20px; font-weight: bold;">{adp_reg}</div>
            <div style="font-size: 11px; color: #666;">已注册适配器</div>
        </div>
        <div style="flex: 1; padding: 10px; background: rgba(33, 150, 243, 0.15); border-radius: 6px; text-align: center;">
            <div style="font-size: 20px; font-weight: bold; color: #1565c0;">{adp_en}</div>
            <div style="font-size: 11px; color: #1565c0;">已启用</div>
        </div>
    </div>

    <div style="margin-bottom: 10px;">
        <div style="font-size: 13px; font-weight: bold; margin-bottom: 6px;">已加载模块</div>
        <div style="font-size: 12px; color: #666;">
            {', '.join(loaded_modules) if loaded_modules else '(无)'}
        </div>
    </div>

    <div>
        <div style="font-size: 13px; font-weight: bold; margin-bottom: 6px;">已启用适配器</div>
        <div style="font-size: 12px; color: #666;">
            {', '.join(enabled_adapters) if enabled_adapters else '(无)'}
        </div>
    </div>
</div>"""

        markdown = f"""**ErisPulse 组件概览**

**模块:** 已注册 {mod_reg} | 已加载 {mod_load}
**适配器:** 已注册 {adp_reg} | 已启用 {adp_en}

已加载模块: {', '.join(loaded_modules) if loaded_modules else '(无)'}
已启用适配器: {', '.join(enabled_adapters) if enabled_adapters else '(无)'}"""

        text = f"""ErisPulse 组件概览

模块: 已注册 {mod_reg} | 已加载 {mod_load}
适配器: 已注册 {adp_reg} | 已启用 {adp_en}

已加载模块: {', '.join(loaded_modules) if loaded_modules else '(无)'}
已启用适配器: {', '.join(enabled_adapters) if enabled_adapters else '(无)'}"""

        return {"html": html, "markdown": markdown, "text": text}

    # ==================== 系统运行状态 ====================

    @classmethod
    def _fmt_uptime(cls, seconds: float) -> str:
        d, s = divmod(int(seconds), 86400)
        h, s = divmod(s, 3600)
        m, s = divmod(s, 60)
        if d:
            return f"{d}天 {h}小时 {m}分"
        if h:
            return f"{h}小时 {m}分"
        if m:
            return f"{m}分 {s}秒"
        return f"{s}秒"

    @classmethod
    def build_system_status(cls, status: Dict) -> Dict[str, str]:
        uptime = cls._fmt_uptime(status.get("uptime_seconds", 0))
        framework = status.get("framework", {})
        system = status.get("system", {})
        fw_ver = framework.get("version", "未知")
        py_ver = framework.get("python_version", "未知")
        plat = system.get("platform", "未知")
        mem_rss = system.get("memory", {}).get("rss_mb", "N/A")
        cpu = system.get("memory", {}).get("cpu_percent", "N/A")
        sys_mem = system.get("memory", {}).get("system_percent", "N/A")

        adapters_info = status.get("adapters", {})
        bots_info = status.get("bots", [])

        adapters_html = ""
        adapters_md = ""
        adapters_text = ""

        for plat_name, plat_status in adapters_info.items():
            running = plat_status.get("running", False)
            badge = cls._status_badge_html("running" if running else "stopped")
            badge_md = cls._status_badge_md("running" if running else "stopped")
            st = cls._status_text("running" if running else "stopped")

            adapters_html += f"""
<div style="padding: 8px 12px; border: 1px solid #e0e0e0; border-radius: 4px; margin-bottom: 4px; display: flex; justify-content: space-between; align-items: center;">
    <span>{plat_name}</span>
    {badge}
</div>"""
            adapters_md += f"- {plat_name} {badge_md}\n"
            adapters_text += f"  {plat_name} [{st}]\n"

        bots_count = len(bots_info)

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">运行状态</div>

    <div style="display: flex; gap: 10px; margin-bottom: 12px;">
        <div style="flex: 1; padding: 10px; background: rgba(76, 175, 80, 0.15); border-radius: 6px; text-align: center;">
            <div style="font-size: 16px; font-weight: bold; color: #2e7d32;">{uptime}</div>
            <div style="font-size: 11px; color: #2e7d32;">运行时间</div>
        </div>
        <div style="flex: 1; padding: 10px; background: rgba(33, 150, 243, 0.15); border-radius: 6px; text-align: center;">
            <div style="font-size: 16px; font-weight: bold; color: #1565c0;">{bots_count}</div>
            <div style="font-size: 11px; color: #1565c0;">在线机器人</div>
        </div>
    </div>

    <div style="border: 1px solid #e0e0e0; padding: 12px; border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 13px; margin-bottom: 4px;"><strong>框架版本:</strong> {fw_ver}</div>
        <div style="font-size: 13px; margin-bottom: 4px;"><strong>Python:</strong> {py_ver}</div>
        <div style="font-size: 13px; margin-bottom: 4px;"><strong>平台:</strong> {plat}</div>
        <div style="font-size: 13px; margin-bottom: 4px;"><strong>内存:</strong> {mem_rss} MB</div>
        <div style="font-size: 13px; margin-bottom: 4px;"><strong>CPU:</strong> {cpu}%</div>
        <div style="font-size: 13px;"><strong>系统内存:</strong> {sys_mem}%</div>
    </div>

    <div style="font-size: 13px; font-weight: bold; margin-bottom: 6px;">适配器状态</div>
    {adapters_html if adapters_html else '<div style="font-size: 12px; color: #666;">(无适配器)</div>'}
</div>"""

        markdown = f"""**运行状态**

运行时间: {uptime} | 在线机器人: {bots_count}

**框架信息**
版本: {fw_ver} | Python: {py_ver} | 平台: {plat}
内存: {mem_rss} MB | CPU: {cpu}% | 系统内存: {sys_mem}%

**适配器状态**
{adapters_md if adapters_md else '(无适配器)'}"""

        text = f"""运行状态

运行时间: {uptime} | 在线机器人: {bots_count}

框架信息
版本: {fw_ver} | Python: {py_ver} | 平台: {plat}
内存: {mem_rss} MB | CPU: {cpu}% | 系统内存: {sys_mem}%

适配器状态
{adapters_text if adapters_text else '  (无适配器)'}"""

        return {"html": html, "markdown": markdown, "text": text}

    # ==================== 适配器状态 ====================

    @classmethod
    def build_adapter_status(cls, adapters: List[Dict]) -> Dict[str, str]:
        items_html = ""
        items_md = ""
        items_text = ""

        for a in adapters:
            status = a.get("status_key", "stopped")
            badge_html = cls._status_badge_html(status)
            badge_md = cls._status_badge_md(status)
            status_text = cls._status_text(status)

            bots_str = ""
            if a.get("bots"):
                bot_lines = []
                for b in a["bots"]:
                    bot_status = b.get("status", "unknown")
                    bot_badge = cls._status_badge_html(bot_status)
                    bot_lines.append(f"""<div style="padding: 6px; border: 1px solid #e0e0e0; border-radius: 4px; margin-bottom: 4px; display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-size: 12px;">{b.get('bot_id', '?')}</span>
                        {bot_badge}
                    </div>""")
                bots_str = "".join(bot_lines)

            items_html += f"""
<div style="padding: 10px; border: 1px solid #e0e0e0; border-radius: 8px; margin-bottom: 8px;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
        <strong style="font-size: 14px;">{a['name']}</strong>
        {badge_html}
    </div>
    <div style="font-size: 12px; color: #666;">版本: {a.get('version', '未知')}</div>
    {bots_str}
</div>"""

            items_md += f"**{a['name']}** {badge_md} (v{a.get('version', '未知')})\n"
            items_text += f"{a['name']} [{status_text}] (v{a.get('version', '未知')})\n"

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">适配器运行状态</div>
    {items_html if items_html else '<div style="font-size: 13px; color: #666;">(无适配器)</div>'}
</div>"""

        markdown = f"**适配器运行状态**\n\n{items_md if items_md else '(无适配器)'}"
        text = f"适配器运行状态\n\n{items_text if items_text else '(无适配器)'}"

        return {"html": html, "markdown": markdown, "text": text}

    # ==================== 管理员列表 ====================

    @classmethod
    def build_admin_list(cls, admins: List[str]) -> Dict[str, str]:
        if not admins:
            return cls.build_info("管理员列表", "当前未配置管理员")

        admin_lines_html = "".join([
            f'<div style="padding: 8px 12px; border: 1px solid #e0e0e0; border-radius: 4px; margin-bottom: 4px; font-size: 13px;">{a}</div>'
            for a in admins
        ])

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">管理员列表</div>
    <div style="padding: 8px; background: rgba(21, 101, 192, 0.1); border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 13px;">共 {len(admins)} 个管理员</div>
    </div>
    {admin_lines_html}
</div>"""

        md_list = "\n".join([f"- {a}" for a in admins])
        markdown = f"**管理员列表** (共 {len(admins)} 个)\n\n{md_list}"
        text = f"管理员列表 (共 {len(admins)} 个)\n\n" + "\n".join([f"  {a}" for a in admins])

        return {"html": html, "markdown": markdown, "text": text}

    # ==================== 配置/存储查看 ====================

    # ==================== 模块市场 ====================

    @classmethod
    def build_store_list(cls, packages: List[Dict], keyword: str = "") -> Dict[str, str]:
        title_suffix = f" - 搜索: {keyword}" if keyword else ""
        items_html = ""
        items_md = ""
        items_text = ""

        for p in packages:
            pkg_name = p.get("package", "")
            mod_name = p.get("module", "")
            desc = p.get("description", "")
            ver = p.get("version", "")
            ptype = p.get("type", "module")
            installed = p.get("installed", False)
            author = p.get("author", "")
            official = p.get("official", False)

            type_label = "适配器" if ptype == "adapter" else "模块"
            installed_badge_html = '<span style="display:inline-block;padding:2px 8px;border-radius:10px;font-size:10px;background:rgba(76,175,80,0.2);color:#2e7d32;">已安装</span>' if installed else ""
            installed_tag_md = " [已安装]" if installed else ""
            installed_tag_text = " [已安装]" if installed else ""
            official_badge_html = '<span style="display:inline-block;padding:2px 8px;border-radius:10px;font-size:10px;background:rgba(156,39,176,0.15);color:#7b1fa2;">官方</span>' if official else ""
            official_tag_md = " [官方]" if official else ""

            desc_short = (desc[:80] + "...") if len(desc) > 80 else desc
            display_name = mod_name or pkg_name

            items_html += f"""
<div style="padding: 10px; border: 1px solid #e0e0e0; border-radius: 6px; margin-bottom: 8px;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
        <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
            <strong style="font-size: 14px;">{display_name}</strong>
            <span style="padding:2px 8px;border-radius:10px;font-size:10px;background:rgba(33,150,243,0.15);color:#1565c0;">{type_label}</span>
            {official_badge_html}
            {installed_badge_html}
            <span style="font-size: 11px; color: #999;">by {author}</span>
        </div>
        <span style="font-size: 11px; color: #666;">v{ver}</span>
    </div>
    <div style="font-size: 12px; color: #666;">{desc_short}</div>
    <div style="font-size: 11px; color: #999; margin-top: 4px;">/安装模块 {pkg_name}</div>
</div>"""

            items_md += f"**{display_name}** v{ver} ({type_label}){official_tag_md}{installed_tag_md} by {author}\n{desc_short}\n/安装模块 {pkg_name}\n\n"
            items_text += f"{display_name} v{ver} ({type_label}){official_tag_md}{installed_tag_text} by {author}\n{desc_short}\n/安装模块 {pkg_name}\n\n"

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">模块市场{title_suffix}</div>
    <div style="padding: 8px; background: rgba(21, 101, 192, 0.1); border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 13px;">共 {len(packages)} 个模块</div>
    </div>
    {items_html}
    <div style="font-size: 11px; color: #999; margin-top: 8px;">使用 /安装模块 <包名> 安装指定模块</div>
</div>"""

        markdown = f"**模块市场**{title_suffix} (共 {len(packages)} 个)\n\n{items_md}使用 /安装模块 <包名> 安装指定模块"
        text = f"模块市场{title_suffix} (共 {len(packages)} 个)\n\n{items_text}使用 /安装模块 <包名> 安装指定模块"

        return {"html": html, "markdown": markdown, "text": text}

    @classmethod
    def build_install_result(cls, package_name: str, success: bool,
                             output_lines: Optional[List[str]] = None,
                             error: str = "") -> Dict[str, str]:
        output_lines = output_lines or []

        if success:
            summary = "\n".join(output_lines[-5:]) if output_lines else "安装完成"

            html = f"""
<div style="padding: 16px; border-radius: 8px;">
    <div style="color: #2e7d32; font-size: 16px; font-weight: bold; margin-bottom: 12px;">安装成功</div>
    <div style="padding: 10px; background: rgba(76, 175, 80, 0.1); border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 14px;"><strong>{package_name}</strong> 已成功安装</div>
    </div>
    <details style="margin-top: 8px;">
        <summary style="font-size: 12px; color: #666; cursor: pointer;">查看安装日志</summary>
        <pre style="padding: 10px; background: #f5f5f5; border-radius: 6px; font-size: 11px; margin-top: 6px; white-space: pre-wrap; word-break: break-all;">{summary}</pre>
    </details>
</div>"""

            md_log = "\n".join(output_lines[-5:]) if output_lines else "安装完成"
            markdown = f"**安装成功**\n\n**{package_name}** 已成功安装\n\n```\n{md_log}\n```"
            text = f"安装成功\n\n{package_name} 已成功安装\n\n{md_log}"
        else:
            err_display = error if error else "未知错误"
            err_short = (err_display[:200] + "...") if len(err_display) > 200 else err_display

            html = f"""
<div style="padding: 16px; border-radius: 8px;">
    <div style="color: #b71c1c; font-size: 16px; font-weight: bold; margin-bottom: 12px;">安装失败</div>
    <div style="padding: 10px; background: rgba(244, 67, 54, 0.1); border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 14px;"><strong>{package_name}</strong> 安装失败</div>
    </div>
    <div style="padding: 10px; background: #f5f5f5; border-radius: 6px;">
        <div style="font-size: 12px; white-space: pre-wrap; word-break: break-all;">{err_short}</div>
    </div>
</div>"""

            markdown = f"**安装失败**\n\n**{package_name}** 安装失败\n\n```\n{err_short}\n```"
            text = f"安装失败\n\n{package_name} 安装失败\n\n{err_short}"

        return {"html": html, "markdown": markdown, "text": text}

    @classmethod
    def build_restart_confirm(cls, package_name: str) -> Dict[str, str]:
        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #e65100; font-size: 14px; font-weight: bold; margin-bottom: 8px;">是否重启以启用模块？</div>
    <div style="font-size: 13px; margin-bottom: 8px;">
        <strong>{package_name}</strong> 已安装完成，需要重启框架才能生效。
    </div>
    <div style="padding: 10px; background: rgba(255, 167, 38, 0.15); border-radius: 6px; margin-bottom: 8px;">
        <div style="font-size: 12px; color: #e65100;">回复 '是' 立即重启，回复 '否' 稍后手动重启</div>
    </div>
    <div style="font-size: 12px; color: #666;">（60秒内有效）</div>
</div>"""

        markdown = f"**是否重启以启用模块？**\n\n**{package_name}** 已安装完成，需要重启框架才能生效。\n\n回复 '是' 立即重启，回复 '否' 稍后手动重启\n（60秒内有效）"
        text = f"是否重启以启用模块？\n\n{package_name} 已安装完成，需要重启框架才能生效。\n\n回复 '是' 立即重启，回复 '否' 稍后手动重启\n（60秒内有效）"

        return {"html": html, "markdown": markdown, "text": text}

    @classmethod
    def build_config_view(cls, key: str, value) -> Dict[str, str]:
        import json

        if value is None:
            val_display = "(未设置)"
            val_html = '<span style="color: #999;">(未设置)</span>'
        elif isinstance(value, (dict, list)):
            val_display = json.dumps(value, indent=2, ensure_ascii=False)
            val_html = f'<pre style="padding: 10px; background: #f5f5f5; border-radius: 6px; font-size: 12px; overflow-x: auto;">{val_display}</pre>'
        else:
            val_display = str(value)
            val_html = f'<div style="padding: 10px; background: #f5f5f5; border-radius: 6px; font-size: 13px;">{val_display}</div>'

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 14px; font-weight: bold; margin-bottom: 8px;">配置项: {key}</div>
    {val_html}
</div>"""

        markdown = f"**配置项: {key}**\n\n```\n{val_display}\n```"
        text = f"配置项: {key}\n\n{val_display}"

        return {"html": html, "markdown": markdown, "text": text}

    @classmethod
    def build_storage_list(cls, keys: List[Dict]) -> Dict[str, str]:
        if not keys:
            return cls.build_info("存储列表", "当前无存储数据")

        items_html = "".join([
            f'<div style="padding: 8px 12px; border: 1px solid #e0e0e0; border-radius: 4px; margin-bottom: 4px; display: flex; justify-content: space-between; align-items: center;"><span style="font-size: 13px;">{k["key"]}</span><span style="font-size: 11px; color: #666;">{k["type"]}</span></div>'
            for k in keys
        ])

        html = f"""
<div style="padding: 12px; border-radius: 8px;">
    <div style="color: #1565c0; font-size: 16px; font-weight: bold; margin-bottom: 12px;">存储键名列表</div>
    <div style="padding: 8px; background: rgba(21, 101, 192, 0.1); border-radius: 6px; margin-bottom: 12px;">
        <div style="font-size: 13px;">共 {len(keys)} 个存储项</div>
    </div>
    {items_html}
</div>"""

        md_list = "\n".join([f"- {k['key']} ({k['type']})" for k in keys])
        markdown = f"**存储键名列表** (共 {len(keys)} 个)\n\n{md_list}"
        text = f"存储键名列表 (共 {len(keys)} 个)\n\n" + "\n".join([f"  {k['key']} ({k['type']})" for k in keys])

        return {"html": html, "markdown": markdown, "text": text}
