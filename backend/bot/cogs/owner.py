from discord.ext import commands
from discord.interactions import Interaction


def valid_user():
    def predicate(ctx: commands.Context | Interaction):
        if isinstance(ctx, Interaction):
            istrue = ctx.user.id == 762484891945664542
        else:
            istrue = ctx.message.author.id == 762484891945664542
        if istrue:
            return istrue
        else:
            raise commands.errors.CheckFailure("你不是管理員")

    return commands.check(predicate)


class Owner(commands.Cog, name="擁有者"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command()
    @valid_user()
    async def synctree(self, ctx):
        await self.bot.tree.sync()
        await ctx.send("同步完成")


async def setup(bot):
    await bot.add_cog(Owner(bot))
