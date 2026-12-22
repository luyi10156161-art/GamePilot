CREATE DATABASE IF NOT EXISTS gamepilot_db
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE gamepilot_db;

-- 1. 用户表（用于JWT登录认证）
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 默认演示账号：gamer / 123456
INSERT IGNORE INTO users (username, password) VALUES ('gamer','123456');

-- 2. 多会话管理表（支持新建对话、切换历史会话、重命名与删除）
CREATE TABLE IF NOT EXISTS chat_sessions (
    id VARCHAR(36) PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    title VARCHAR(120) NOT NULL DEFAULT '新对话',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_sess_user_updated (username, updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 短期对话历史表（关联 session_id，并持久化单轮轨迹/商品卡元数据）
CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    session_id VARCHAR(36) DEFAULT NULL,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    meta_json MEDIUMTEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_time (username, created_at),
    INDEX idx_user_session (username, session_id, id)
)ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. 长期记忆 / 玩家画像表（跨会话全局共享：硬件配置、操作偏好、游戏进度等）
CREATE TABLE IF NOT EXISTS player_profiles (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    memory_key VARCHAR(64) NOT NULL,
    memory_value VARCHAR(500) NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_key (username, memory_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. 平台自营商品表（CDKey / 加速器 / 游戏外设）
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sku VARCHAR(64) NOT NULL UNIQUE,
    category ENUM('cdkey', 'accelerator', 'peripheral') NOT NULL COMMENT '商品类别',
    game_tag VARCHAR(100) NOT NULL COMMENT '关联游戏，如 黑神话：悟空 / 影之刃 / 云顶之弈 / 通用',
    title VARCHAR(200) NOT NULL,
    subtitle VARCHAR(255) DEFAULT '',
    original_price DECIMAL(10, 2) NOT NULL,
    sale_price DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL DEFAULT 100,
    highlights TEXT COMMENT '卖点与适用说明',
    rating DECIMAL(3, 1) DEFAULT 4.9,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_cat_game (category, game_tag)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. 模拟订单表
CREATE TABLE IF NOT EXISTS orders (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_no VARCHAR(64) NOT NULL UNIQUE,
    username VARCHAR(50) NOT NULL,
    product_id INT NOT NULL,
    product_title VARCHAR(200) NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(30) DEFAULT 'PAID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_order_user (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 插入初始自营商品数据（覆盖黑神话、影之刃、云顶之弈三大场景）
INSERT IGNORE INTO products
(sku, category, game_tag, title, subtitle, original_price, sale_price, stock, highlights, rating)
VALUES
('CDKEY-BMW-STD', 'cdkey', '黑神话：悟空',
 '《黑神话：悟空》Steam 国区正版标准版 CDKey', '极光官方渠道 · 自动发货秒入库',
 268.00, 238.00, 500, '比 Steam 原价立省 30 元，支持云存档与全成就，官方正版包售后', 4.9),

('CDKEY-BMW-DLX', 'cdkey', '黑神话：悟空',
 '《黑神话：悟空》Steam 豪华版 CDKey（含铜云棒/百戏套装）', '开荒前期神器套装一步到位',
 328.00, 289.00, 200, '附带前期高性价比武器铜云棒与防具百戏套，大幅降低第一二回开荒难度', 4.9),

('CDKEY-PBZ-STD', 'cdkey', '影之刃',
 '《影之刃》系列正版 PC 激活码 / 典藏礼包', '暗黑武侠动作爽游 · 即买即玩',
 248.00, 218.00, 300, '国区直充/激活，附赠初期心法养成资源包，支持高刷与手柄震动', 4.8),

('ACC-TFT-PBE-30', 'accelerator', '云顶之弈',
 '极光电竞加速器 · 云顶之弈 PBE 美测服 + 国服双线月卡', '抢先体验新赛季 · 稳定低延迟不丢包',
 35.00, 19.90, 999, '专享北美 PBE 独享节点，延迟低至 120ms 不掉线，同时支持 Steam 商店/社区加速', 4.9),

('ACC-ALL-90', 'accelerator', '通用',
 '极光电竞加速器 · 全平台季卡（90天可暂停）', 'Steam / 拳头客户端 / 主机全覆盖',
 88.00, 59.00, 999, '支持时长随时暂停不浪费，覆盖《云顶之弈》外服与 Steam 高速下载', 4.8),

('PERIPH-PAD-PRO', 'peripheral', '黑神话：悟空,影之刃',
 '飞智冰原狼3 / 霍尔摇杆无线游戏手柄（动作游戏特调）', '0 死区霍尔摇杆 · 完美适配黑神话与影之刃',
 229.00, 189.00, 150, '支持 PC/Steam 原生识别，微动肩键闪避更跟手，自带背键可映射识破/格挡连招', 4.9),

('PERIPH-PAD-ELITE', 'peripheral', '黑神话：悟空,影之刃',
 '微软 Xbox Series 无线手柄 + 官方无线接收器套装', 'PC 动作游戏黄金标准 · 扳机震动',
 499.00, 429.00, 80, 'Windows 免驱即插即用，人体工学防滑握把，长时间打 Boss 不累手', 5.0);