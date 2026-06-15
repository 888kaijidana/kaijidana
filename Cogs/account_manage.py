import discord
from discord import app_commands, ui
from discord.ext import commands
from Cogs.utils import is_allowed
from Cogs.nyanko_editor import CloudEditor

class CreateAccountModal(ui.Modal, title="新規アカウント作成"):
    confirm = ui.TextInput(
        label="確認（「作成」と入力）",
        placeholder="作成",
        required=True
    )

    def __init__(self, user, guild, bot):
        super().__init__()
        self.user = user
        self.guild = guild
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        if self.confirm.value != "作成":
            return await interaction.followup.send(
                embed=discord.Embed(title="キャンセル", description="「作成」と入力してください", color=0xff0000),
                ephemeral=True
            )

        try:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="作成中",
                    description="新規アカウントを作成中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            import bcsfe.core as bc
            bc.core_data.init_data()

            tmp_save = bc.SaveFile(cc=bc.CountryCode("ja"), load=False)
            tmp_save.init_save()

            tmp_handler = bc.ServerHandler(tmp_save, print=False)

            new_iq = tmp_handler.get_new_inquiry_code()
            if new_iq is None:
                return await interaction.followup.send(
                    embed=discord.Embed(title="作成失敗", description="サーバーへの接続に失敗しました", color=0xff0000),
                    ephemeral=True
                )
            tmp_save.inquiry_code = new_iq

            result = tmp_handler.get_codes()

            if result is None:
                return await interaction.followup.send(
                    embed=discord.Embed(title="作成失敗", description="新規アカウントの作成に失敗しました", color=0xff0000),
                    ephemeral=True
                )

            new_code, new_pin = result

            dm_embed = discord.Embed(title="新規アカウント作成 完了", color=0x2ecc71)
            dm_embed.add_field(name="引継ぎコード", value=f"`{new_code}`", inline=False)
            dm_embed.add_field(name="PIN", value=f"`{new_pin}`", inline=False)
            dm_embed.set_footer(text="必ず保存してください")
            try:
                await self.user.send(embed=dm_embed)
            except:
                pass

            await interaction.followup.send(
                embed=discord.Embed(title="完了", description="新規アカウントを作成しました\n引継ぎコードをDMで送信しました", color=0x2ecc71),
                ephemeral=True
            )

        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(title="エラー", description=f"```{str(e)}```", color=0xff0000),
                ephemeral=True
            )

class CopyAccountModal(ui.Modal, title="アカウント複製"):
    transfer_code = ui.TextInput(
        label="引継ぎコード",
        placeholder="引継ぎコード",
        required=True
    )
    pin = ui.TextInput(
        label="PIN",
        placeholder="PIN",
        required=True
    )

    def __init__(self, user, guild, bot):
        super().__init__()
        self.user = user
        self.guild = guild
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="複製中",
                    description="アカウントをダウンロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            editor = CloudEditor(
                self.transfer_code.value,
                self.pin.value,
                self.user,
                self.guild.id,
                modifications=[]
            )

            if not editor.download_save():
                return await interaction.followup.send(
                    embed=discord.Embed(title="ダウンロード失敗", description="引継ぎコードまたはPINが正しくありません", color=0xff0000),
                    ephemeral=True
                )

            original_save_data = editor.save_data
            
            await interaction.followup.send(
                embed=discord.Embed(
                    title="複製中",
                    description="複製版をアップロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            new_code, new_pin = editor.upload_save()
            if not (new_code and new_pin):
                return await interaction.followup.send(
                    embed=discord.Embed(title="複製失敗", description=editor.last_error, color=0xff0000),
                    ephemeral=True
                )

            editor.save_data = original_save_data
            orig_new_code, orig_new_pin = editor.upload_save()

            dm_embed = discord.Embed(title="アカウント複製 完了", color=0x2ecc71)
            if orig_new_code and orig_new_pin:
                dm_embed.add_field(name="元アカウント コード", value=f"`{orig_new_code}`", inline=False)
                dm_embed.add_field(name="元アカウント PIN", value=f"`{orig_new_pin}`", inline=False)
            else:
                dm_embed.add_field(name="元アカウント", value="再発行失敗（手動で再発行してください）", inline=False)
            dm_embed.add_field(name="複製アカウント コード", value=f"`{new_code}`", inline=False)
            dm_embed.add_field(name="複製アカウント PIN", value=f"`{new_pin}`", inline=False)
            dm_embed.set_footer(text="どちらも新しいコードで引継ぎしてください")

            try:
                await self.user.send(embed=dm_embed)
            except:
                pass

            await interaction.followup.send(
                embed=discord.Embed(title="完了", description="複製が完了しました\n元・複製アカウント両方のコードをDMで送信しました", color=0x2ecc71),
                ephemeral=True
            )

        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(title="エラー", description=f"```{str(e)}```", color=0xff0000),
                ephemeral=True
            )

class RestoreAccountModal(ui.Modal, title="アカウント復旧"):
    transfer_code = ui.TextInput(
        label="引継ぎコード",
        placeholder="引継ぎコード",
        required=True
    )
    pin = ui.TextInput(
        label="PIN",
        placeholder="PIN",
        required=True
    )

    def __init__(self, user, guild, bot):
        super().__init__()
        self.user = user
        self.guild = guild
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="復旧中",
                    description="セーブファイルをダウンロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            editor = CloudEditor(
                self.transfer_code.value,
                self.pin.value,
                self.user,
                self.guild.id,
                modifications=[]
            )

            if not editor.download_save():
                return await interaction.followup.send(
                    embed=discord.Embed(title="ダウンロード失敗", description="引継ぎコードまたはPINが正しくありません", color=0xff0000),
                    ephemeral=True
                )

            try:
                import bcsfe.core as bc
                bc.core_data.init_data()
                data = bc.Data(editor.save_data)
                save = bc.SaveFile(dt=data, cc=bc.CountryCode("ja"))

                if hasattr(save, 'show_ban_message'):
                    save.show_ban_message = False
                if hasattr(save, 'rank_up_sale_value'):
                    save.rank_up_sale_value = 0
                save.max_rank_up_sale()

                out = save.to_data()
                editor.save_data = out.to_bytes()
            except Exception as e:
                return await interaction.followup.send(
                    embed=discord.Embed(title="復旧処理失敗", description=str(e), color=0xff0000),
                    ephemeral=True
                )

            await interaction.followup.send(
                embed=discord.Embed(
                    title="復旧中",
                    description="セーブファイルをアップロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            new_code, new_pin = editor.upload_save()
            if new_code and new_pin:
                dm_embed = discord.Embed(title="アカウント復旧 完了", color=0x2ecc71)
                dm_embed.add_field(name="新しい引継ぎコード", value=f"`{new_code}`", inline=False)
                dm_embed.add_field(name="PIN", value=f"`{new_pin}`", inline=False)
                try:
                    await self.user.send(embed=dm_embed)
                except:
                    pass
                await interaction.followup.send(
                    embed=discord.Embed(title="完了", description="復旧が完了しました\n新しい引継ぎコードをDMで送信しました", color=0x2ecc71),
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    embed=discord.Embed(title="アップロード失敗", description=editor.last_error, color=0xff0000),
                    ephemeral=True
                )

        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(title="エラー", description=f"```{str(e)}```", color=0xff0000),
                ephemeral=True
            )

class AccountManageCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="create_account", description="新規アカウントを作成")
    @is_allowed()
    async def create_account(self, interaction: discord.Interaction):
        await interaction.response.send_modal(CreateAccountModal(interaction.user, interaction.guild, self.bot))

    @app_commands.command(name="copy_account", description="アカウントを複製")
    @is_allowed()
    async def copy_account(self, interaction: discord.Interaction):
        await interaction.response.send_modal(CopyAccountModal(interaction.user, interaction.guild, self.bot))

    @app_commands.command(name="restore_account", description="アカウントを復旧")
    @is_allowed()
    async def restore_account(self, interaction: discord.Interaction):
        await interaction.response.send_modal(RestoreAccountModal(interaction.user, interaction.guild, self.bot))

async def setup(bot):
    await bot.add_cog(AccountManageCog(bot))
EOFcat > Cogs/account_manage.py << 'EOF'
import discord
from discord import app_commands, ui
from discord.ext import commands
from Cogs.utils import is_allowed
from Cogs.nyanko_editor import CloudEditor

class CreateAccountModal(ui.Modal, title="新規アカウント作成"):
    confirm = ui.TextInput(
        label="確認（「作成」と入力）",
        placeholder="作成",
        required=True
    )

    def __init__(self, user, guild, bot):
        super().__init__()
        self.user = user
        self.guild = guild
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        if self.confirm.value != "作成":
            return await interaction.followup.send(
                embed=discord.Embed(title="キャンセル", description="「作成」と入力してください", color=0xff0000),
                ephemeral=True
            )

        try:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="作成中",
                    description="新規アカウントを作成中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            import bcsfe.core as bc
            bc.core_data.init_data()

            tmp_save = bc.SaveFile(cc=bc.CountryCode("ja"), load=False)
            tmp_save.init_save()

            tmp_handler = bc.ServerHandler(tmp_save, print=False)

            new_iq = tmp_handler.get_new_inquiry_code()
            if new_iq is None:
                return await interaction.followup.send(
                    embed=discord.Embed(title="作成失敗", description="サーバーへの接続に失敗しました", color=0xff0000),
                    ephemeral=True
                )
            tmp_save.inquiry_code = new_iq

            result = tmp_handler.get_codes()

            if result is None:
                return await interaction.followup.send(
                    embed=discord.Embed(title="作成失敗", description="新規アカウントの作成に失敗しました", color=0xff0000),
                    ephemeral=True
                )

            new_code, new_pin = result

            dm_embed = discord.Embed(title="新規アカウント作成 完了", color=0x2ecc71)
            dm_embed.add_field(name="引継ぎコード", value=f"`{new_code}`", inline=False)
            dm_embed.add_field(name="PIN", value=f"`{new_pin}`", inline=False)
            dm_embed.set_footer(text="必ず保存してください")
            try:
                await self.user.send(embed=dm_embed)
            except:
                pass

            await interaction.followup.send(
                embed=discord.Embed(title="完了", description="新規アカウントを作成しました\n引継ぎコードをDMで送信しました", color=0x2ecc71),
                ephemeral=True
            )

        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(title="エラー", description=f"```{str(e)}```", color=0xff0000),
                ephemeral=True
            )

class CopyAccountModal(ui.Modal, title="アカウント複製"):
    transfer_code = ui.TextInput(
        label="引継ぎコード",
        placeholder="引継ぎコード",
        required=True
    )
    pin = ui.TextInput(
        label="PIN",
        placeholder="PIN",
        required=True
    )

    def __init__(self, user, guild, bot):
        super().__init__()
        self.user = user
        self.guild = guild
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="複製中",
                    description="アカウントをダウンロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            editor = CloudEditor(
                self.transfer_code.value,
                self.pin.value,
                self.user,
                self.guild.id,
                modifications=[]
            )

            if not editor.download_save():
                return await interaction.followup.send(
                    embed=discord.Embed(title="ダウンロード失敗", description="引継ぎコードまたはPINが正しくありません", color=0xff0000),
                    ephemeral=True
                )

            original_save_data = editor.save_data
            
            await interaction.followup.send(
                embed=discord.Embed(
                    title="複製中",
                    description="複製版をアップロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            new_code, new_pin = editor.upload_save()
            if not (new_code and new_pin):
                return await interaction.followup.send(
                    embed=discord.Embed(title="複製失敗", description=editor.last_error, color=0xff0000),
                    ephemeral=True
                )

            editor.save_data = original_save_data
            orig_new_code, orig_new_pin = editor.upload_save()

            dm_embed = discord.Embed(title="アカウント複製 完了", color=0x2ecc71)
            if orig_new_code and orig_new_pin:
                dm_embed.add_field(name="元アカウント コード", value=f"`{orig_new_code}`", inline=False)
                dm_embed.add_field(name="元アカウント PIN", value=f"`{orig_new_pin}`", inline=False)
            else:
                dm_embed.add_field(name="元アカウント", value="再発行失敗（手動で再発行してください）", inline=False)
            dm_embed.add_field(name="複製アカウント コード", value=f"`{new_code}`", inline=False)
            dm_embed.add_field(name="複製アカウント PIN", value=f"`{new_pin}`", inline=False)
            dm_embed.set_footer(text="どちらも新しいコードで引継ぎしてください")

            try:
                await self.user.send(embed=dm_embed)
            except:
                pass

            await interaction.followup.send(
                embed=discord.Embed(title="完了", description="複製が完了しました\n元・複製アカウント両方のコードをDMで送信しました", color=0x2ecc71),
                ephemeral=True
            )

        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(title="エラー", description=f"```{str(e)}```", color=0xff0000),
                ephemeral=True
            )

class RestoreAccountModal(ui.Modal, title="アカウント復旧"):
    transfer_code = ui.TextInput(
        label="引継ぎコード",
        placeholder="引継ぎコード",
        required=True
    )
    pin = ui.TextInput(
        label="PIN",
        placeholder="PIN",
        required=True
    )

    def __init__(self, user, guild, bot):
        super().__init__()
        self.user = user
        self.guild = guild
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="復旧中",
                    description="セーブファイルをダウンロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            editor = CloudEditor(
                self.transfer_code.value,
                self.pin.value,
                self.user,
                self.guild.id,
                modifications=[]
            )

            if not editor.download_save():
                return await interaction.followup.send(
                    embed=discord.Embed(title="ダウンロード失敗", description="引継ぎコードまたはPINが正しくありません", color=0xff0000),
                    ephemeral=True
                )

            try:
                import bcsfe.core as bc
                bc.core_data.init_data()
                data = bc.Data(editor.save_data)
                save = bc.SaveFile(dt=data, cc=bc.CountryCode("ja"))

                if hasattr(save, 'show_ban_message'):
                    save.show_ban_message = False
                if hasattr(save, 'rank_up_sale_value'):
                    save.rank_up_sale_value = 0
                save.max_rank_up_sale()

                out = save.to_data()
                editor.save_data = out.to_bytes()
            except Exception as e:
                return await interaction.followup.send(
                    embed=discord.Embed(title="復旧処理失敗", description=str(e), color=0xff0000),
                    ephemeral=True
                )

            await interaction.followup.send(
                embed=discord.Embed(
                    title="復旧中",
                    description="セーブファイルをアップロード中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            new_code, new_pin = editor.upload_save()
            if new_code and new_pin:
                dm_embed = discord.Embed(title="アカウント復旧 完了", color=0x2ecc71)
                dm_embed.add_field(name="新しい引継ぎコード", value=f"`{new_code}`", inline=False)
                dm_embed.add_field(name="PIN", value=f"`{new_pin}`", inline=False)
                try:
                    await self.user.send(embed=dm_embed)
                except:
                    pass
                await interaction.followup.send(
                    embed=discord.Embed(title="完了", description="復旧が完了しました\n新しい引継ぎコードをDMで送信しました", color=0x2ecc71),
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    embed=discord.Embed(title="アップロード失敗", description=editor.last_error, color=0xff0000),
                    ephemeral=True
                )

        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(title="エラー", description=f"```{str(e)}```", color=0xff0000),
                ephemeral=True
            )

class AccountManageCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="create_account", description="新規アカウントを作成")
    @is_allowed()
    async def create_account(self, interaction: discord.Interaction):
        await interaction.response.send_modal(CreateAccountModal(interaction.user, interaction.guild, self.bot))

    @app_commands.command(name="copy_account", description="アカウントを複製")
    @is_allowed()
    async def copy_account(self, interaction: discord.Interaction):
        await interaction.response.send_modal(CopyAccountModal(interaction.user, interaction.guild, self.bot))

    @app_commands.command(name="restore_account", description="アカウントを復旧")
    @is_allowed()
    async def restore_account(self, interaction: discord.Interaction):
        await interaction.response.send_modal(RestoreAccountModal(interaction.user, interaction.guild, self.bot))

async def setup(bot):
    await bot.add_cog(AccountManageCog(bot))
