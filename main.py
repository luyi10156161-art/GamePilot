from core.chat_service import ChatService


def main():
    print("🎮 欢迎使用 GamePilot（游智领航）A2A 游戏决策与攻略助手 [CLI 模式]")
    print("输入 'memory' 查看玩家画像 | 'clear' 清空记忆 | 'quit' 退出\n")

    service = ChatService(username="gamer")

    while True:
        user_input = input("\n玩家 > ").strip()
        if not user_input:
            continue
        if user_input.lower() == "quit":
            print("GG WP！期待下次开黑！")
            break
        if user_input.lower() == "memory":
            print("当前玩家画像:", service.memory.get_profile())
            continue
        if user_input.lower() == "clear":
            service.memory.clear()
            print("已清空当前账号的对话与玩家画像记忆。")
            continue

        print("\nGamePilot > ", end="", flush=True)
        for event in service.chat_stream(user_input):
            if event["type"] == "trace":
                print(f"\n  ⚡ [{event['step']}] {event['detail']} ({event['elapsed']}s)")
            elif event["type"] == "token":
                print(event["content"], end="", flush=True)
            elif event["type"] == "cards":
                print("\n\n  🛒 [推荐商品卡片]:")
                for p in event["products"]:
                    print(f"    - {p['title']} | 现价 ¥{p['sale_price']} (原价 ¥{p['original_price']})")
        print()


if __name__ == "__main__":
    main()
