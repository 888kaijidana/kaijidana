import discord
from discord import app_commands, ui
from discord.ext import commands
from Cogs.utils import is_allowed
from Cogs.nyanko_editor import CloudEditor


class TalentCustomizerModal(ui.Modal, title="本能レベルカスタマイザー"):
    """ユーザーが本能レベルを手動で入力するモーダル"""
    
    cat_id = ui.TextInput(
        label="キャラID *",
        placeholder="例: 0, 1, 5, 100",
        required=True
    )
    
    talent_level = ui.TextInput(
        label="本能レベル *",
        placeholder="例: 100, 500, 999, 1000",
        required=True
    )
    
    transfer_code = ui.TextInput(
        label="引継ぎコード *",
        placeholder="引継ぎコード",
        required=True
    )
    
    pin = ui.TextInput(
        label="PIN *",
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
            # 入力値のバリデーション
            try:
                cat_id = int(self.cat_id.value)
                talent_level = int(self.talent_level.value)
            except ValueError:
                return await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ 入力エラー",
                        description="キャラIDと本能レベルは数字で入力してください",
                        color=0xff0000
                    ),
                    ephemeral=True
                )

            # 入力値の範囲チェック
            if cat_id < 0:
                return await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ エラー",
                        description="キャラIDは0以上の数値を指定してください",
                        color=0xff0000
                    ),
                    ephemeral=True
                )

            if talent_level < 1 or talent_level > 9999:
                return await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ エラー",
                        description="本能レベルは1〜9999の範囲で指定してください",
                        color=0xff0000
                    ),
                    ephemeral=True
                )

            # 処理中メッセージを送信
            await interaction.followup.send(
                embed=discord.Embed(
                    title="🔄 処理中",
                    description=f"キャラID: {cat_id}\n本能レベル: {talent_level}\n\nセーブファイルを処理中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            # 改造リスト作成
            modifications = [
                {
                    'name': f'カスタム本能:{cat_id}:{talent_level}',
                    'price': 0,
                    'quantity': 1,
                    'subtotal': 0
                }
            ]

            # CloudEditorで改造を実行
            editor = CloudEditor(
                self.transfer_code.value,
                self.pin.value,
                self.user,
                self.guild.id,
                modifications=modifications
            )

            # セーブファイルをダウンロード
            if not editor.download_save():
                return await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ ダウンロード失敗",
                        description="引継ぎコードまたはPINが正しくありません",
                        color=0xff0000
                    ),
                    ephemeral=True
                )

            # 改造を適用
            if not editor.apply_modifications():
                return await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ 改造失敗",
                        description=editor.last_error,
                        color=0xff0000
                    ),
                    ephemeral=True
                )

            # セーブファイルをアップロード
            new_code, new_pin = editor.upload_save()

            if new_code and new_pin:
                # DM送信
                dm_embed = discord.Embed(
                    title="✅ 本能レベル設定完了",
                    color=0x2ecc71
                )
                dm_embed.add_field(name="キャラID", value=str(cat_id), inline=True)
                dm_embed.add_field(name="本能レベル", value=str(talent_level), inline=True)
                dm_embed.add_field(name="", value="", inline=False)
                dm_embed.add_field(name="新しい引継ぎコード", value=f"`{new_code}`", inline=False)
                dm_embed.add_field(name="PIN", value=f"`{new_pin}`", inline=False)
                dm_embed.set_footer(text="必ず保存してください")

                try:
                    await self.user.send(embed=dm_embed)
                except:
                    pass

                # 完了メッセージ
                confirm_embed = discord.Embed(
                    title="✅ 改造完了",
                    description=f"キャラID {cat_id} の本能レベルを {talent_level} に設定しました\n新しい引継ぎコードをDMで送信しました",
                    color=0x2ecc71
                )
                await interaction.followup.send(embed=confirm_embed, ephemeral=True)
            else:
                await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ アップロード失敗",
                        description=editor.last_error,
                        color=0xff0000
                    ),
                    ephemeral=True
                )

        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ エラー",
                    description=f"```{str(e)}```",
                    color=0xff0000
                ),
                ephemeral=True
            )


class TalentCustomizerCog(commands.Cog):
    """本能レベルをカスタマイズするコマンド"""
    
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="talent_customize",
        description="本能レベルをカスタマイズ（キャラID と レベルを指定）"
    )
    @is_allowed()
    async def talent_customize(self, interaction: discord.Interaction):
        """
        本能レベルをカスタマイズするコマンド
        使用例: /talent_customize -> モーダルでキャラID と本能レベルを入力
        """
        modal = TalentCustomizerModal(interaction.user, interaction.guild, self.bot)
        await interaction.response.send_modal(modal)

    @app_commands.command(
        name="talent_help",
        description="本能レベルカスタマイズの使い方を表示"
    )
    async def talent_help(self, interaction: discord.Interaction):
        """使い方の説明を表示"""
        embed = discord.Embed(
            title="📖 本能レベルカスタマイザー 使い方",
            description="キャラクターの本能レベルをカスタマイズできます",
            color=0x3498db
        )

        embed.add_field(
            name="📝 基本的な使い方",
            value="```\n/talent_customize\n```\nコマンドを実行してモーダルフォームを開きます",
            inline=False
        )

        embed.add_field(
            name="🔢 入力フォーマット",
            value="**キャラID**: キャラクターのID（0から始まります）\n"
                  "**本能レベル**: 1〜9999の範囲で設定できます\n"
                  "**引継ぎコード**: ゲームの引継ぎコード\n"
                  "**PIN**: ゲームのPIN",
            inline=False
        )

        embed.add_field(
            name="✨ 使用例",
            value="```\nキャラID: 5\n本能レベル: 1000\n```\nキャラID 5（ウシ）の本能レベルを 1000 に設定します",
            inline=False
        )

        embed.add_field(
            name="⚠️ 注意事項",
            value="• キャラIDは0から始まります\n"
                  "• 本能レベルは1～9999の範囲で設定してください\n"
                  "• 改造後、新しい引継ぎコードをゲームに登録してください\n"
                  "• 引継ぎコードとPINは確実に保存してください",
            inline=False
        )

        embed.add_field(
            name="🎯 対応キャラ例",
            value="```\n0: ネコ\n1: ネコ＋\n5: ウシ\n10: トリ\n```\n※詳細はゲーム内を確認してください",
            inline=False
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(TalentCustomizerCog(bot))
