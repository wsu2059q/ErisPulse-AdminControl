import asyncio
import os
import subprocess
import sys
import threading
import time
import json
from typing import Dict, List, Optional

from ErisPulse.Core.Bases import BaseModule
from ErisPulse.Core.Event import command
from ErisPulse import sdk

from .templates import AdminTemplates


class Main(BaseModule):

    min_sdk_version = "2.10.0"

    def __init__(self):
        self.sdk = sdk
        self.logger = sdk.logger.get_child("AdminControl")
        self.config = self._load_config()
        self._templates = AdminTemplates
        self._start_time = time.time()
        self._install_tasks: Dict[str, dict] = {}
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def _load_config(self):
        config = self.sdk.config.getConfig("AdminControl", {})
        if not config:
            default_config = {
                "admins": [],
            }
            self.sdk.config.setConfig("AdminControl", default_config)
            return default_config

        if "admins" not in config:
            config["admins"] = []
            self.sdk.config.setConfig("AdminControl", config)
        return config

    def _get_admins(self):
        return self.config.get("admins", [])

    def is_admin(self, event):
        admins = self._get_admins()
        if not admins:
            return False

        user_id = str(event.get_user_id()) if event.get_user_id() else ""
        group_id = str(event.get_group_id()) if event.get_group_id() else ""

        if user_id and user_id in [str(a) for a in admins]:
            return True
        if group_id and group_id in [str(a) for a in admins]:
            return True
        return False

    @staticmethod
    def get_load_strategy():
        from ErisPulse.loaders import ModuleLoadStrategy
        return ModuleLoadStrategy(lazy_load=False, priority=100)

    async def on_load(self, event):
        self._loop = asyncio.get_running_loop()
        self.logger.info("AdminControl 模块正在加载...")
        self._register_commands()
        self.logger.info("AdminControl 模块已加载")
        return True

    async def on_unload(self, event):
        for handler in self._handlers:
            try:
                command.unregister(handler)
            except Exception:
                pass
        self.logger.info("AdminControl 模块已卸载")
        return True

    # ==================== 消息发送 ====================

    async def _send_template(self, event, template: Dict[str, str]):
        platform = event.get_platform()
        adapter = self.sdk.adapter.get(platform)

        if adapter:
            try:
                supported = self.sdk.adapter.list_sends(platform)
            except Exception:
                supported = []

            detail_type = "private" if event.is_private_message() else "group"
            target_id = event.get_user_id() if detail_type == "private" else event.get_group_id()

            if supported and "Html" in supported:
                try:
                    await adapter.Send.To(detail_type, target_id).Html(template["html"])
                    return
                except Exception:
                    pass

            if supported and "Markdown" in supported:
                try:
                    await adapter.Send.To(detail_type, target_id).Markdown(template["markdown"])
                    return
                except Exception:
                    pass

        await event.reply(template["text"])

    # ==================== 命令注册 ====================

    def _register_commands(self):
        self._handlers = []

        def _reg(cmd_names, group, help_text, handler, **kwargs):
            @command(cmd_names, group=group, help=help_text, **kwargs)
            async def _wrapper(event):
                await handler(event)
            self._handlers.append(_wrapper)

        # ===== 查看类命令（无需管理员权限） =====

        _reg(["列表模块", "lm"], "list", "列出所有已注册的模块", self._list_modules)
        _reg(["列表适配器", "la"], "list", "列出所有已注册的适配器", self._list_adapters)
        _reg(["全部组件", "ls"], "list", "列出所有组件（模块和适配器）", self._list_all)
        _reg(["状态", "status"], "status", "查看框架运行状态", self._system_status)
        _reg(["适配器状态", "adapter-status"], "adapter", "查看适配器运行状态", self._adapter_status)
        _reg(["管理员列表", "list-admins"], "admin", "列出所有管理员", self._list_admins)

        # ===== 模块市场（需要管理员权限） =====

        _reg(["模块市场", "store"], "store", "查看远程模块市场",
             self._store_list, usage="模块市场 [关键词]", permission=lambda e: self.is_admin(e))

        _reg(["安装模块", "install"], "store", "从市场安装模块",
             self._store_install, usage="安装模块 <包名>", permission=lambda e: self.is_admin(e))

        # ===== 管理类命令（需要管理员权限） =====

        _reg(["重启框架", "restart"], "framework", "重启 ErisPulse 框架",
             self._restart_framework, permission=lambda e: self.is_admin(e))

        _reg(["重载模块", "rm"], "module", "重新加载指定模块",
             self._reload_module, usage="重载模块 <模块名>", permission=lambda e: self.is_admin(e))

        _reg(["加载模块", "load-module"], "module", "加载指定模块",
             self._load_module, usage="加载模块 <模块名>", permission=lambda e: self.is_admin(e))

        _reg(["卸载模块", "um"], "module", "卸载指定模块",
             self._unload_module, usage="卸载模块 <模块名>", permission=lambda e: self.is_admin(e))

        _reg(["启用模块", "enable-module"], "module", "启用指定模块",
             self._enable_module, usage="启用模块 <模块名>", permission=lambda e: self.is_admin(e))

        _reg(["禁用模块", "disable-module"], "module", "禁用指定模块",
             self._disable_module, usage="禁用模块 <模块名>", permission=lambda e: self.is_admin(e))

        _reg(["启动适配器", "start-adapter"], "adapter", "启动指定适配器",
             self._start_adapter, usage="启动适配器 <适配器名>", permission=lambda e: self.is_admin(e))

        _reg(["停止适配器", "stop-adapter"], "adapter", "停止指定适配器",
             self._stop_adapter, usage="停止适配器 <适配器名>", permission=lambda e: self.is_admin(e))

        _reg(["重启适配器", "restart-adapter"], "adapter", "重启指定适配器",
             self._restart_adapter, usage="重启适配器 <适配器名>", permission=lambda e: self.is_admin(e))

        _reg(["启用适配器", "enable-adapter"], "adapter", "启用指定适配器",
             self._enable_adapter, usage="启用适配器 <适配器名>", permission=lambda e: self.is_admin(e))

        _reg(["禁用适配器", "disable-adapter"], "adapter", "禁用指定适配器",
             self._disable_adapter, usage="禁用适配器 <适配器名>", permission=lambda e: self.is_admin(e))

        _reg(["获取配置", "get-config"], "config", "获取配置项",
             self._get_config, usage="获取配置 <配置键>", permission=lambda e: self.is_admin(e))

        _reg(["设置配置", "set-config"], "config", "设置配置项",
             self._set_config, usage="设置配置 <配置键> <值>", permission=lambda e: self.is_admin(e))

        _reg(["添加管理员", "add-admin"], "admin", "添加管理员",
             self._add_admin, usage="添加管理员 <用户ID/群组ID>", permission=lambda e: self.is_admin(e))

        _reg(["移除管理员", "remove-admin"], "admin", "移除管理员",
             self._remove_admin, usage="移除管理员 <用户ID/群组ID>", permission=lambda e: self.is_admin(e))

        _reg(["获取存储", "get-storage"], "storage", "获取存储值",
             self._get_storage, usage="获取存储 <键名>", permission=lambda e: self.is_admin(e))

        _reg(["设置存储", "set-storage"], "storage", "设置存储值",
             self._set_storage, usage="设置存储 <键名> <值>", permission=lambda e: self.is_admin(e))

        _reg(["删除存储", "delete-storage"], "storage", "删除存储值",
             self._delete_storage, usage="删除存储 <键名>", permission=lambda e: self.is_admin(e))

        _reg(["存储列表", "list-storage"], "storage", "列出所有存储键名",
             self._list_storage, permission=lambda e: self.is_admin(e))

    async def _require_admin(self, event):
        if not self.is_admin(event):
            await self._send_template(event, self._templates.build_permission_denied())
            return False
        return True

    # ==================== 查看类命令实现 ====================

    async def _list_modules(self, event):
        from ErisPulse.finders import ModuleFinder

        finder = ModuleFinder()
        registered = finder.get_all_names()
        loaded = self.sdk.module.list_loaded()

        modules = []
        for name in registered:
            info = finder.get_module_info(name)
            is_loaded = name in loaded
            modules.append({
                "name": name,
                "version": info.get("version", "未知") if info else "未知",
                "package": info.get("package", "本地") if info else "本地",
                "status": "loaded" if is_loaded else "unloaded",
            })

        template = self._templates.build_module_list(modules, len(registered))
        await self._send_template(event, template)

    async def _list_adapters(self, event):
        from ErisPulse.finders import AdapterFinder

        finder = AdapterFinder()
        registered = finder.get_all_names()
        items = self.sdk.adapter.list_items()

        adapters = []
        for name in registered:
            info = finder.get_adapter_info(name)
            is_enabled = items.get(name, False)
            bots = self.sdk.adapter.list_bots(name).get(name, {})

            adapters.append({
                "name": name,
                "version": info.get("version", "未知") if info else "未知",
                "package": info.get("package", "本地") if info else "本地",
                "status": "enabled" if is_enabled else "disabled",
                "bots": [{"bot_id": bid, "status": bd.get("status", "unknown")} for bid, bd in bots.items()],
            })

        template = self._templates.build_adapter_list(adapters, len(registered))
        await self._send_template(event, template)

    async def _list_all(self, event):
        from ErisPulse.finders import ModuleFinder, AdapterFinder

        module_finder = ModuleFinder()
        adapter_finder = AdapterFinder()

        modules_registered = module_finder.get_all_names()
        adapters_registered = adapter_finder.get_all_names()
        loaded_modules = self.sdk.module.list_loaded()
        adapter_items = self.sdk.adapter.list_items()
        enabled_adapters = [k for k, v in adapter_items.items() if v]

        data = {
            "modules": {"registered": len(modules_registered), "loaded": len(loaded_modules)},
            "adapters": {"registered": len(adapters_registered), "enabled": len(enabled_adapters)},
            "loaded_modules": list(loaded_modules),
            "enabled_adapters": enabled_adapters,
        }

        template = self._templates.build_overview(data)
        await self._send_template(event, template)

    async def _system_status(self, event):
        try:
            import importlib.metadata
            fw_version = importlib.metadata.version("ErisPulse")
        except Exception:
            fw_version = "未知"

        import platform as pf

        mem = {}
        try:
            import psutil
            proc = psutil.Process(os.getpid())
            mem["rss_mb"] = round(proc.memory_info().rss / 1024 / 1024, 1)
            mem["cpu_percent"] = proc.cpu_percent()
            mem["system_percent"] = psutil.virtual_memory().percent
        except ImportError:
            mem = {"rss_mb": "N/A", "cpu_percent": "N/A", "system_percent": "N/A"}

        adapters_info = {}
        for plat_name in self.sdk.adapter.list_registered():
            running = self.sdk.adapter.is_running(plat_name) if hasattr(self.sdk.adapter, 'is_running') else bool(self.sdk.adapter.get(plat_name))
            adapters_info[plat_name] = {"running": running}

        bots = []
        for p, bs in self.sdk.adapter.list_bots().items():
            for bid, bd in bs.items():
                if bd.get("status") == "online":
                    bots.append({"platform": p, "bot_id": bid})

        status = {
            "uptime_seconds": time.time() - self._start_time,
            "framework": {
                "version": fw_version,
                "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            },
            "system": {
                "platform": pf.system(),
                "memory": mem,
            },
            "adapters": adapters_info,
            "bots": bots,
        }

        template = self._templates.build_system_status(status)
        await self._send_template(event, template)

    async def _adapter_status(self, event):
        from ErisPulse.finders import AdapterFinder

        args = event.get_command_args()
        finder = AdapterFinder()

        if args:
            adapter_name = args[0]
            if not self.sdk.adapter.exists(adapter_name):
                await self._send_template(event, self._templates.build_not_found("适配器", adapter_name))
                return

            info = finder.get_adapter_info(adapter_name)
            is_enabled = self.sdk.adapter.is_enabled(adapter_name)
            is_running = bool(self.sdk.adapter.get(adapter_name))

            if is_running:
                status_key = "running"
            elif is_enabled:
                status_key = "enabled"
            else:
                status_key = "disabled"

            bots_raw = self.sdk.adapter.list_bots(adapter_name).get(adapter_name, {})
            bots = [{"bot_id": bid, "status": bd.get("status", "unknown")} for bid, bd in bots_raw.items()]

            adapters = [{
                "name": adapter_name,
                "version": info.get("version", "未知") if info else "未知",
                "status_key": status_key,
                "bots": bots,
            }]
        else:
            registered = finder.get_all_names()
            items = self.sdk.adapter.list_items()
            adapters = []

            for name in registered:
                info = finder.get_adapter_info(name)
                is_enabled = items.get(name, False)
                is_running = bool(self.sdk.adapter.get(name))

                if is_running:
                    status_key = "running"
                elif is_enabled:
                    status_key = "enabled"
                else:
                    status_key = "disabled"

                bots_raw = self.sdk.adapter.list_bots(name).get(name, {})
                bots = [{"bot_id": bid, "status": bd.get("status", "unknown")} for bid, bd in bots_raw.items()]

                adapters.append({
                    "name": name,
                    "version": info.get("version", "未知") if info else "未知",
                    "status_key": status_key,
                    "bots": bots,
                })

        template = self._templates.build_adapter_status(adapters)
        await self._send_template(event, template)

    async def _list_admins(self, event):
        admins = self._get_admins()
        template = self._templates.build_admin_list([str(a) for a in admins])
        await self._send_template(event, template)

    # ==================== 框架管理 ====================

    async def _restart_framework(self, event):
        await self._send_template(event, self._templates.build_processing("正在重启 ErisPulse 框架..."))

        try:
            import asyncio
            async def _delayed():
                await asyncio.sleep(0.5)
                await self.sdk.restart()
            asyncio.create_task(_delayed())
        except Exception as e:
            self.logger.error(f"重启框架时出错: {e}")
            await self._send_template(event, self._templates.build_error("重启失败", str(e)))

    # ==================== 模块管理 ====================

    async def _reload_module(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("重载模块 <模块名>"))
            return

        module_name = args[0]

        if not self.sdk.module.is_loaded(module_name):
            await self._send_template(event, self._templates.build_info("提示", f"模块 '{module_name}' 未加载"))
            return

        await self._send_template(event, self._templates.build_processing(f"正在重新加载模块 '{module_name}'..."))

        try:
            success = await self.sdk.module.unload(module_name)
            if success:
                success = await self.sdk.module.load(module_name)
                if success:
                    await self._send_template(event, self._templates.build_success(f"模块 '{module_name}' 已重新加载"))
                else:
                    await self._send_template(event, self._templates.build_error("加载失败", f"模块 '{module_name}' 加载失败"))
            else:
                await self._send_template(event, self._templates.build_error("卸载失败", f"模块 '{module_name}' 卸载失败"))
        except Exception as e:
            self.logger.error(f"重新加载模块 {module_name} 时出错: {e}")
            await self._send_template(event, self._templates.build_error("操作失败", str(e)))

    async def _load_module(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("加载模块 <模块名>"))
            return

        module_name = args[0]

        if self.sdk.module.is_loaded(module_name):
            await self._send_template(event, self._templates.build_already_status("模块", module_name, "已加载"))
            return

        if not self.sdk.module.exists(module_name):
            await self._send_template(event, self._templates.build_not_found("模块", module_name))
            return

        await self._send_template(event, self._templates.build_processing(f"正在加载模块 '{module_name}'..."))

        try:
            success = await self.sdk.module.load(module_name)
            if success:
                await self._send_template(event, self._templates.build_success(f"模块 '{module_name}' 已加载"))
            else:
                await self._send_template(event, self._templates.build_error("加载失败", f"模块 '{module_name}' 加载失败"))
        except Exception as e:
            self.logger.error(f"加载模块 {module_name} 时出错: {e}")
            await self._send_template(event, self._templates.build_error("操作失败", str(e)))

    async def _unload_module(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("卸载模块 <模块名>"))
            return

        module_name = args[0]

        if not self.sdk.module.is_loaded(module_name):
            await self._send_template(event, self._templates.build_info("提示", f"模块 '{module_name}' 未加载"))
            return

        await self._send_template(event, self._templates.build_processing(f"正在卸载模块 '{module_name}'..."))

        try:
            success = await self.sdk.module.unload(module_name)
            if success:
                await self._send_template(event, self._templates.build_success(f"模块 '{module_name}' 已卸载"))
            else:
                await self._send_template(event, self._templates.build_error("卸载失败", f"模块 '{module_name}' 卸载失败"))
        except Exception as e:
            self.logger.error(f"卸载模块 {module_name} 时出错: {e}")
            await self._send_template(event, self._templates.build_error("操作失败", str(e)))

    async def _enable_module(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("启用模块 <模块名>"))
            return

        module_name = args[0]

        if not self.sdk.module.exists(module_name):
            await self._send_template(event, self._templates.build_not_found("模块", module_name))
            return

        if self.sdk.module.is_enabled(module_name):
            await self._send_template(event, self._templates.build_already_status("模块", module_name, "已启用"))
            return

        success = self.sdk.module.enable(module_name)
        if success:
            await self._send_template(event, self._templates.build_success(f"模块 '{module_name}' 已启用"))
        else:
            await self._send_template(event, self._templates.build_error("操作失败", f"启用模块 '{module_name}' 失败"))

    async def _disable_module(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("禁用模块 <模块名>"))
            return

        module_name = args[0]

        if not self.sdk.module.exists(module_name):
            await self._send_template(event, self._templates.build_not_found("模块", module_name))
            return

        if not self.sdk.module.is_enabled(module_name):
            await self._send_template(event, self._templates.build_already_status("模块", module_name, "已禁用"))
            return

        success = self.sdk.module.disable(module_name)
        if success:
            await self._send_template(event, self._templates.build_success(f"模块 '{module_name}' 已禁用"))
        else:
            await self._send_template(event, self._templates.build_error("操作失败", f"禁用模块 '{module_name}' 失败"))

    # ==================== 适配器管理 ====================

    async def _start_adapter(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("启动适配器 <适配器名>"))
            return

        adapter_name = args[0]

        if not self.sdk.adapter.exists(adapter_name):
            await self._send_template(event, self._templates.build_not_found("适配器", adapter_name))
            return

        if not self.sdk.adapter.is_enabled(adapter_name):
            await self._send_template(event, self._templates.build_info("提示", f"适配器 '{adapter_name}' 已禁用，请先启用"))
            return

        await self._send_template(event, self._templates.build_processing(f"正在启动适配器 '{adapter_name}'..."))

        try:
            await self.sdk.adapter.startup([adapter_name])
            await self._send_template(event, self._templates.build_success(f"适配器 '{adapter_name}' 已启动"))
        except Exception as e:
            self.logger.error(f"启动适配器 {adapter_name} 时出错: {e}")
            await self._send_template(event, self._templates.build_error("启动失败", str(e)))

    async def _stop_adapter(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("停止适配器 <适配器名>"))
            return

        adapter_name = args[0]

        if not self.sdk.adapter.exists(adapter_name):
            await self._send_template(event, self._templates.build_not_found("适配器", adapter_name))
            return

        await self._send_template(event, self._templates.build_processing(f"正在停止适配器 '{adapter_name}'..."))

        try:
            adapter_instance = self.sdk.adapter.get(adapter_name)
            if adapter_instance:
                await adapter_instance.shutdown()
                await self._send_template(event, self._templates.build_success(f"适配器 '{adapter_name}' 已停止"))
            else:
                await self._send_template(event, self._templates.build_info("提示", f"适配器 '{adapter_name}' 未在运行"))
        except Exception as e:
            self.logger.error(f"停止适配器 {adapter_name} 时出错: {e}")
            await self._send_template(event, self._templates.build_error("停止失败", str(e)))

    async def _restart_adapter(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("重启适配器 <适配器名>"))
            return

        adapter_name = args[0]

        if not self.sdk.adapter.exists(adapter_name):
            await self._send_template(event, self._templates.build_not_found("适配器", adapter_name))
            return

        await self._send_template(event, self._templates.build_processing(f"正在重启适配器 '{adapter_name}'..."))

        try:
            adapter_instance = self.sdk.adapter.get(adapter_name)
            if adapter_instance:
                await adapter_instance.shutdown()

            await self.sdk.adapter.startup([adapter_name])
            await self._send_template(event, self._templates.build_success(f"适配器 '{adapter_name}' 已重启"))
        except Exception as e:
            self.logger.error(f"重启适配器 {adapter_name} 时出错: {e}")
            await self._send_template(event, self._templates.build_error("重启失败", str(e)))

    async def _enable_adapter(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("启用适配器 <适配器名>"))
            return

        adapter_name = args[0]

        if not self.sdk.adapter.exists(adapter_name):
            await self._send_template(event, self._templates.build_not_found("适配器", adapter_name))
            return

        if self.sdk.adapter.is_enabled(adapter_name):
            await self._send_template(event, self._templates.build_already_status("适配器", adapter_name, "已启用"))
            return

        success = self.sdk.adapter.enable(adapter_name)
        if success:
            await self._send_template(event, self._templates.build_success(f"适配器 '{adapter_name}' 已启用，使用 /启动适配器 启动它"))
        else:
            await self._send_template(event, self._templates.build_error("操作失败", f"启用适配器 '{adapter_name}' 失败"))

    async def _disable_adapter(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("禁用适配器 <适配器名>"))
            return

        adapter_name = args[0]

        if not self.sdk.adapter.exists(adapter_name):
            await self._send_template(event, self._templates.build_not_found("适配器", adapter_name))
            return

        if not self.sdk.adapter.is_enabled(adapter_name):
            await self._send_template(event, self._templates.build_already_status("适配器", adapter_name, "已禁用"))
            return

        success = self.sdk.adapter.disable(adapter_name)
        if success:
            await self._send_template(event, self._templates.build_success(f"适配器 '{adapter_name}' 已禁用"))
        else:
            await self._send_template(event, self._templates.build_error("操作失败", f"禁用适配器 '{adapter_name}' 失败"))

    # ==================== 配置管理 ====================

    async def _get_config(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("获取配置 <配置键>"))
            return

        config_key = args[0]
        value = self.sdk.config.getConfig(config_key)

        template = self._templates.build_config_view(config_key, value)
        await self._send_template(event, template)

    async def _set_config(self, event):
        args = event.get_command_args()
        if len(args) < 2:
            await self._send_template(event, self._templates.build_usage_error("设置配置 <配置键> <值>"))
            return

        config_key = args[0]
        value_str = " ".join(args[1:])

        try:
            if value_str.startswith("{") or value_str.startswith("["):
                value = json.loads(value_str)
            else:
                value = value_str
        except json.JSONDecodeError:
            value = value_str

        success = self.sdk.config.setConfig(config_key, value)
        if success:
            await self._send_template(event, self._templates.build_success(f"配置 '{config_key}' 已设置"))
        else:
            await self._send_template(event, self._templates.build_error("操作失败", f"设置配置 '{config_key}' 失败"))

    # ==================== 管理员管理 ====================

    async def _add_admin(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("添加管理员 <用户ID/群组ID>"))
            return

        admin_id = args[0]
        admins = self._get_admins()

        if admin_id in [str(a) for a in admins]:
            await self._send_template(event, self._templates.build_already_status("管理员", admin_id, "已存在"))
            return

        admins.append(admin_id)
        self.config["admins"] = admins
        self.sdk.config.setConfig("AdminControl", self.config)

        await self._send_template(event, self._templates.build_success(f"'{admin_id}' 已添加为管理员"))

    async def _remove_admin(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("移除管理员 <用户ID/群组ID>"))
            return

        admin_id = args[0]
        admins = self._get_admins()

        if admin_id not in [str(a) for a in admins]:
            await self._send_template(event, self._templates.build_not_found("管理员", admin_id))
            return

        admins.remove(admin_id)
        self.config["admins"] = admins
        self.sdk.config.setConfig("AdminControl", self.config)

        await self._send_template(event, self._templates.build_success(f"'{admin_id}' 已从管理员列表中移除"))

    # ==================== 存储管理 ====================

    async def _get_storage(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("获取存储 <键名>"))
            return

        key = args[0]
        value = self.sdk.storage.get(key)

        template = self._templates.build_config_view(f"存储: {key}", value)
        await self._send_template(event, template)

    async def _set_storage(self, event):
        args = event.get_command_args()
        if len(args) < 2:
            await self._send_template(event, self._templates.build_usage_error("设置存储 <键名> <值>"))
            return

        key = args[0]
        value_str = " ".join(args[1:])

        try:
            if value_str.startswith("{") or value_str.startswith("["):
                value = json.loads(value_str)
            else:
                value = value_str
        except json.JSONDecodeError:
            value = value_str

        self.sdk.storage.set(key, value)
        await self._send_template(event, self._templates.build_success(f"存储键 '{key}' 已设置"))

    async def _delete_storage(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("删除存储 <键名>"))
            return

        key = args[0]
        self.sdk.storage.delete(key)
        await self._send_template(event, self._templates.build_success(f"存储键 '{key}' 已删除"))

    async def _list_storage(self, event):
        keys = self.sdk.storage.get_all_keys()

        key_list = []
        for k in keys:
            value = self.sdk.storage.get(k)
            key_list.append({"key": k, "type": type(value).__name__})

        template = self._templates.build_storage_list(key_list)
        await self._send_template(event, template)

    # ==================== 模块市场 ====================

    async def _store_list(self, event):
        args = event.get_command_args()
        keyword = args[0] if args else ""

        await self._send_template(event, self._templates.build_processing("正在获取远程模块列表..."))

        try:
            from ErisPulse.CLI.utils import PackageManager
            pm = PackageManager()
            remote = await pm.get_remote_packages()
        except Exception as e:
            self.logger.error(f"获取远程模块列表失败: {e}")
            await self._send_template(event, self._templates.build_error("获取失败", str(e)))
            return

        if remote is None:
            await self._send_template(event, self._templates.build_error("获取失败", "无法连接到远程仓库"))
            return

        packages = []
        if isinstance(remote, list):
            packages = remote
        elif isinstance(remote, dict):
            category_map = {"modules": "module", "adapters": "adapter", "cli_extensions": "cli_extension"}
            if any(k in remote for k in category_map):
                for category_key, type_name in category_map.items():
                    category_data = remote.get(category_key, {})
                    if not isinstance(category_data, dict):
                        continue
                    for mod_name, mod_info in category_data.items():
                        if not isinstance(mod_info, dict):
                            continue
                        entry = dict(mod_info)
                        entry["name"] = mod_name
                        entry["module"] = mod_name
                        entry.setdefault("type", type_name)
                        packages.append(entry)
            else:
                for pkg_name, pkg_info in remote.items():
                    if isinstance(pkg_info, dict):
                        entry = dict(pkg_info)
                        entry.setdefault("name", pkg_name)
                        packages.append(entry)
                    else:
                        packages.append({"name": pkg_name, "version": str(pkg_info)})

        if keyword:
            kw_lower = keyword.lower()
            packages = [p for p in packages if kw_lower in str(p.get("name", "")).lower()
                        or kw_lower in str(p.get("package", "")).lower()
                        or kw_lower in str(p.get("description", "")).lower()]

        if not packages:
            if keyword:
                await self._send_template(event, self._templates.build_info("模块市场", f"未找到与 '{keyword}' 相关的模块"))
            else:
                await self._send_template(event, self._templates.build_info("模块市场", "远程仓库暂无可用模块"))
            return

        from ErisPulse.finders import ModuleFinder
        installed_names = set()
        try:
            finder = ModuleFinder()
            installed_names = set(finder.get_all_names())
        except Exception:
            pass

        items = []
        for p in packages[:20]:
            pkg_pip_name = p.get("package", "")
            mod_name = p.get("name", p.get("module", ""))
            desc = p.get("description", "")
            ver = p.get("version", "")
            ptype = p.get("type", "module")
            author = p.get("author", "")
            official = p.get("official", False)
            is_installed = mod_name in installed_names if mod_name else False

            items.append({
                "package": pkg_pip_name,
                "module": mod_name,
                "description": desc,
                "version": ver,
                "type": ptype,
                "author": author,
                "official": official,
                "installed": is_installed,
            })

        template = self._templates.build_store_list(items, keyword=keyword)
        await self._send_template(event, template)

    async def _store_install(self, event):
        args = event.get_command_args()
        if not args:
            await self._send_template(event, self._templates.build_usage_error("安装模块 <包名>"))
            return

        package_name = args[0]

        await self._send_template(event, self._templates.build_processing(f"正在安装 '{package_name}'，请稍候..."))

        task_id = f"{package_name}_{int(time.time())}"
        self._install_tasks[task_id] = {
            "status": "pending",
            "package": package_name,
        }

        t = threading.Thread(
            target=self._run_pip_install,
            args=([package_name], task_id),
            daemon=True,
        )
        t.start()

        for _ in range(300):
            await asyncio.sleep(1)
            info = self._install_tasks.get(task_id, {})
            if info.get("status") in ("success", "error", "timeout"):
                break

        info = self._install_tasks.get(task_id, {})
        status = info.get("status", "unknown")

        if status == "success":
            template = self._templates.build_install_result(
                package_name, True,
                info.get("output", []),
            )
            await self._send_template(event, template)

            await self._send_template(event, self._templates.build_restart_confirm(package_name))

            reply = await event.wait_reply(timeout=60)
            if reply:
                text = reply.get_text().strip().lower()
                if text in ["是", "yes", "y", "确认", "重启", "restart"]:
                    await self._restart_framework(event)
                else:
                    await self._send_template(event, self._templates.build_info("提示", f"模块 '{package_name}' 已安装，重启后生效。使用 /重启框架 手动重启。"))
            else:
                await self._send_template(event, self._templates.build_info("提示", f"模块 '{package_name}' 已安装，重启后生效。使用 /重启框架 手动重启。"))

        elif status == "timeout":
            await self._send_template(event, self._templates.build_error("安装超时", f"安装 '{package_name}' 超时（5分钟），请稍后检查安装状态"))
        else:
            err_msg = info.get("error", info.get("message", "未知错误"))
            await self._send_template(event, self._templates.build_install_result(
                package_name, False, [],
                error=err_msg,
            ))

        self._install_tasks.pop(task_id, None)

    def _run_pip_install(self, packages: List[str], task_id: str):
        cmd = [sys.executable, "-m", "pip", "install"] + packages
        self._install_tasks[task_id]["status"] = "running"

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1,
            )
            stdout_lines = []
            stderr_lines = []

            def _read_pipe(pipe, lines):
                try:
                    for line in iter(pipe.readline, ""):
                        lines.append(line.rstrip())
                except Exception:
                    pass
                pipe.close()

            t_out = threading.Thread(target=_read_pipe, args=(proc.stdout, stdout_lines))
            t_err = threading.Thread(target=_read_pipe, args=(proc.stderr, stderr_lines))
            t_out.start()
            t_err.start()

            try:
                proc.wait(timeout=300)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                self._install_tasks[task_id]["status"] = "timeout"
                return

            t_out.join(timeout=10)
            t_err.join(timeout=10)

            if proc.returncode == 0:
                self._install_tasks[task_id]["status"] = "success"
                self._install_tasks[task_id]["output"] = stdout_lines[-20:]
            else:
                self._install_tasks[task_id]["status"] = "error"
                self._install_tasks[task_id]["error"] = "\n".join(stderr_lines[-10:]) if stderr_lines else "Unknown error"

        except Exception as e:
            self._install_tasks[task_id]["status"] = "error"
            self._install_tasks[task_id]["error"] = str(e)
