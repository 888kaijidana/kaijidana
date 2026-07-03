import discord
from discord import app_commands, ui
from discord.ext import commands
from Cogs.utils import is_allowed
from Cogs.nyanko_editor import CloudEditor

# 本能名のマッピング辞書（日本語名 -> インデックス）
# BCSFE での本能順序に基づいています
TALENT_NAMES = {
    "hp": 0,
    "攻撃力": 1,
    "スピード": 2,
    "クリティカル": 3,
    "ノックバック": 4,
    "freeze免疫": 5,
    "スロー免疫": 6,
    "weakened免疫": 7,
    "ワイプ免疫": 8,
    "波動免疫": 9,
    "毒免疫": 10,
    "範囲拡大": 11,
    "持続時間アップ": 12,
}

class TalentAdvancedModal(ui.Modal, title="本能レベル詳細カスタマイザー"):
    """本能IDを指定してカスタマイズするモーダル"""
    
    cat_id = ui.TextInput(
        label="キャラID *",
        placeholder="例: 0, 1, 5, 100",
        required=True
    )
    
    talent_ids = ui.TextInput(
        label="本能ID（空白区切り） *",
        placeholder="例: 攻撃力 スピード クリティカル",
        required=True,
        style=discord.TextStyle.long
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

            # 本能IDを空白で分割して解析
            talent_id_list = self.talent_ids.value.strip().split()
            if not talent_id_list:
                return await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ エラー",
                        description="本能IDを空白区切りで入力してください",
                        color=0xff0000
                    ),
                    ephemeral=True
                )

            # 本能IDをインデックスに変換
            talent_indices = []
            invalid_talents = []
            
            for talent_name in talent_id_list:
                if talent_name in TALENT_NAMES:
                    talent_indices.append(TALENT_NAMES[talent_name])
                else:
                    invalid_talents.append(talent_name)
            
            if invalid_talents:
                valid_talents = ", ".join(TALENT_NAMES.keys())
                return await interaction.followup.send(
                    embed=discord.Embed(
                        title="❌ 本能ID エラー",
                        description=f"不正な本能ID: {', '.join(invalid_talents)}\n\n対応している本能ID:\n{valid_talents}",
                        color=0xff0000
                    ),
                    ephemeral=True
                )

            # 処理中メッセージを送信
            talents_text = ", ".join(talent_id_list)
            await interaction.followup.send(
                embed=discord.Embed(
                    title="🔄 処理中",
                    description=f"キャラID: {cat_id}\n本能: {talents_text}\n本能レベル: {talent_level}\n\nセーブファイルを処理中...",
                    color=0xFFB700
                ),
                ephemeral=True
            )

            # 改造リスト作成
            modifications = [
                {
                    'name': f'カスタム本能詳細:{cat_id}:{",".join(map(str, talent_indices))}:{talent_level}',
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
                dm_embed.add_field(name="本能", value=talents_text, inline=True)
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
                    description=f"キャラID {cat_id} の本能レベルを {talent_level} に設定しました\n本能: {talents_text}\n新しい引継ぎコードをDMで送信しました",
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
        name="talent",
        description="本能レベルをカスタマイズ（複数本能対応・空白区切り）"
    )
    @is_allowed()
    async def talent_customize(self, interaction: discord.Interaction):
        """
        本能レベルをカスタマイズするコマンド
        使用例: /talent -> モーダルで詳細を入力
        """
        modal = TalentAdvancedModal(interaction.user, interaction.guild, self.bot)
        await interaction.response.send_modal(modal)

    @app_commands.command(
        name="talent_help",
        description="本能カスタマイザーの使い方と本能一覧を表示"
    )
    async def talent_help(self, interaction: discord.Interaction):
        """使い方の説明を表示"""
        embed = discord.Embed(
            title="📖 本能レベルカスタマイザー 完全ガイド",
            description="複数の本能を同時にカスタマイズできます（空白区切り対応）",
            color=0x3498db
        )

        embed.add_field(
            name="📝 基本的な使い方",
            value="```\n/talent\n```\nコマンドを実行してモーダルフォームを開きます",
            inline=False
        )

        embed.add_field(
            name="🔢 入力フォーマット",
            value="**キャラID**: キャラクターのID（0から始まります）\n"
                  "**本能ID**: 本能名を**空白区切り**で複数指定可能\n"
                  "**本能レベル**: 1〜9999の範囲で設定できます\n"
                  "**引継ぎコード**: ゲームの引継ぎコード\n"
                  "**PIN**: ゲームのPIN",
            inline=False
        )

        embed.add_field(
            name="✨ 使用例1（単一本能）",
            value="```\nキャラID: 5\n本能ID: 攻撃力\n本能レベル: 1000\n```\n攻撃力のみを1000に設定",
            inline=False
        )

        embed.add_field(
            name="✨ 使用例2（複数本能・空白区切り）",
            value="```\nキャラID: 5\n本能ID: 攻撃力 スピード クリティカル\n本能レベル: 800\n```\n3つの本能を同時に800に設定",
            inline=False
        )

        # 対応している本能一覧
        talents_list = "\n".join([f"• {name}" for name in TALENT_NAMES.keys()])
        embed.add_field(
            name="🎯 対応している本能ID一覧",
            value=talents_list,
            inline=False
        )

        embed.add_field(
            name="⚠️ 注意事項",
            value="• キャラIDは0から始まります\n"
                  "• 本能IDは正確に入力してください（大文字小文字は区別しません）\n"
                  "• 本能レベルは1～9999の範囲で設定してください\n"
                  "• 複数の本能は**空白で区切って**入力してください\n"
                  "• 改造後、新しい引継ぎコードをゲームに登録してください\n"
                  "• 引継ぎコー���とPINは確実に保存してください",
            inline=False
        )

        embed.add_field(
            name="💡 ヒント",
            value="本能IDを間違えた場合は、エラーメッセージで対応している本能ID一覧が表示されます。",
            inline=False
        )

        embed.set_footer(text="本能レベルカスタマイザー v2.1 - 完全対応版")
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(TalentCustomizerCog(bot))
