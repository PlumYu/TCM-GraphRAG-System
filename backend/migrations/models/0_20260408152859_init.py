from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        CREATE TABLE IF NOT EXISTS `users` (
    `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `deleted_at` DATETIME(6),
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `username` VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    `email` VARCHAR(100) NOT NULL UNIQUE COMMENT '邮箱',
    `hashed_password` VARCHAR(255) NOT NULL COMMENT '加密密码',
    `is_active` BOOL NOT NULL COMMENT '是否激活' DEFAULT 1,
    `is_superuser` BOOL NOT NULL COMMENT '是否管理员' DEFAULT 0,
    `gender` VARCHAR(10) NOT NULL COMMENT '性别: 男/女',
    `constitutions` JSON COMMENT '中医九种体质标签列表',
    KEY `idx_users_usernam_266d85` (`username`),
    KEY `idx_users_email_133a6f` (`email`)
) CHARACTER SET utf8mb4 COMMENT='用户模型，用于认证和个人信息管理。';
CREATE TABLE IF NOT EXISTS `drugs` (
    `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `name` VARCHAR(255) NOT NULL COMMENT '药品名称',
    `ingredients` LONGTEXT NOT NULL COMMENT '主要成分',
    `character` LONGTEXT COMMENT '性状',
    `specification` VARCHAR(255) COMMENT '规格',
    `functions` LONGTEXT NOT NULL COMMENT '主治功能',
    `adverse_reactions` LONGTEXT COMMENT '不良反应',
    `precautions` LONGTEXT COMMENT '注意事项',
    KEY `idx_drugs_name_a32e25` (`name`)
) CHARACTER SET utf8mb4 COMMENT='中药模型.';
CREATE TABLE IF NOT EXISTS `chat_history` (
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `session_id` VARCHAR(64) NOT NULL,
    `session_title` VARCHAR(100),
    `role` VARCHAR(20) NOT NULL,
    `content` LONGTEXT NOT NULL,
    `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    `user_id` INT NOT NULL,
    CONSTRAINT `fk_chat_his_users_42b68395` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
    KEY `idx_chat_histor_session_772cce` (`session_id`),
    KEY `idx_chat_histor_user_id_175a22` (`user_id`),
    KEY `idx_chat_histor_user_id_efa930` (`user_id`, `session_id`)
) CHARACTER SET utf8mb4 COMMENT='对话历史模型。';
CREATE TABLE IF NOT EXISTS `documents` (
    `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `deleted_at` DATETIME(6),
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `filename` VARCHAR(255) NOT NULL COMMENT 'Original filename',
    `storage_path` VARCHAR(500) NOT NULL COMMENT 'UUID-based disk path',
    `file_type` VARCHAR(10) NOT NULL COMMENT 'pdf/docx/txt/md',
    `file_size` INT NOT NULL COMMENT 'File size in bytes',
    `status` VARCHAR(20) NOT NULL COMMENT 'pending/parsing/chunking/embedding/completed/error' DEFAULT 'pending',
    `chunk_count` INT NOT NULL COMMENT 'Number of chunks created' DEFAULT 0,
    `error_message` LONGTEXT COMMENT 'Error details if failed',
    `user_id` INT NOT NULL,
    CONSTRAINT `fk_document_users_a34eb111` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
    KEY `idx_documents_user_id_a6d509` (`user_id`)
) CHARACTER SET utf8mb4 COMMENT='用户上传文档模型，跟踪解析和索引状态。';
CREATE TABLE IF NOT EXISTS `aerich` (
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `version` VARCHAR(255) NOT NULL,
    `app` VARCHAR(100) NOT NULL,
    `content` JSON NOT NULL
) CHARACTER SET utf8mb4;"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        """


MODELS_STATE = (
    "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"
    "x/8BDSZt1Q=="
)
