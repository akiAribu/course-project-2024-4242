-- \i C:/Users/musta/Desktop/Cursach/script.sql
GRANT ALL ON DATABASE your_db_name TO your_user_name;
GRANT ALL ON SCHEMA public TO your_user_name;
GRANT ALL ON ALL TABLES IN SCHEMA public TO your_user_name;

GRANT SELECT ON SEQUENCE "User_user_id_seq" TO user1;
GRANT USAGE ON SEQUENCE "User_user_id_seq" TO user1;
GRANT UPDATE ON SEQUENCE "User_user_id_seq" TO user1;

GRANT SELECT ON SEQUENCE "Club_club_id_seq" TO user1;
GRANT USAGE ON SEQUENCE "Club_club_id_seq" TO user1;
GRANT UPDATE ON SEQUENCE "Club_club_id_seq" TO user1;

GRANT SELECT ON SEQUENCE "Project_project_id_seq" TO user1;
GRANT USAGE ON SEQUENCE "Project_project_id_seq" TO user1;
GRANT UPDATE ON SEQUENCE "Project_project_id_seq" TO user1;
-- Таблица для хранения изображений
DROP TABLE IF EXISTS "UserPost";
DROP TABLE IF EXISTS "ProjectPost";
DROP TABLE IF EXISTS "Image";
DROP TABLE IF EXISTS "ClubMember";
DROP TABLE IF EXISTS "ProjectMember";
DROP TABLE IF EXISTS "User";
DROP TABLE IF EXISTS "Project";
DROP TABLE IF EXISTS "Club";

CREATE TABLE "Image" (
    "image_url" VARCHAR(255) PRIMARY KEY,
    "format" VARCHAR(50) NOT NULL,
    "size" INT NOT NULL,
    "upload_date" TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица пользователей
CREATE TABLE "User" (
    "user_id" SERIAL PRIMARY KEY,
    "username" VARCHAR(100) NOT NULL UNIQUE,
    "user_image_url" VARCHAR(255),
    "email" VARCHAR(255) NOT NULL,
    "password" VARCHAR(255) NOT NULL,   -- Поле для хранения хеша пароля
    "bio" TEXT,
    "contact_info" VARCHAR(255),
    "created_date" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_username UNIQUE ("username")  -- Уникальность пары email/username
);

-- Таблица клубов
CREATE TABLE "Club" (
    "club_id" SERIAL PRIMARY KEY,
    "club_image_url" VARCHAR(255),
    "name" VARCHAR(100) NOT NULL,
    "description" TEXT,
    "created_by" INT NOT NULL,
    "created_date" TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица проектов
CREATE TABLE "Project" (
    "project_id" SERIAL PRIMARY KEY,
    "club_id" INT NOT NULL,
    "name" VARCHAR(100) NOT NULL,
    "description" TEXT,
    "start_date" DATE,
    "end_date" DATE,
    "created_by" INT NOT NULL,
    FOREIGN KEY ("club_id") REFERENCES "Club" ("club_id")
);

-- Таблица участников клуба
CREATE TABLE "ClubMember" (
    "user_id" INT NOT NULL,
    "club_id" INT NOT NULL,
    "role" VARCHAR(50),
    "join_date" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY ("user_id", "club_id"),
    FOREIGN KEY ("user_id") REFERENCES "User" ("user_id"),
    FOREIGN KEY ("club_id") REFERENCES "Club" ("club_id")
);

-- Таблица участников проекта
CREATE TABLE "ProjectMember" (
    "user_id" INT NOT NULL,
    "project_id" INT NOT NULL,
    "role" VARCHAR(50),
    "join_date" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY ("user_id", "project_id"),
    FOREIGN KEY ("user_id") REFERENCES "User" ("user_id"),
    FOREIGN KEY ("project_id") REFERENCES "Project" ("project_id")
);

-- Таблица пользовательских постов
CREATE TABLE "UserPost" (
    "user_id" INT NOT NULL,
    "image_url" VARCHAR(255) NOT NULL,
    "caption" TEXT,
    "created_date" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY ("user_id", "image_url"),
    FOREIGN KEY ("user_id") REFERENCES "User" ("user_id"),
    FOREIGN KEY ("image_url") REFERENCES "Image" ("image_url")
);

-- Таблица постов проекта
CREATE TABLE "ProjectPost" (
    "image_url" VARCHAR(255) NOT NULL,
    "project_id" INT NOT NULL,
    "caption" TEXT,
    "created_date" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY ("image_url", "project_id"),
    FOREIGN KEY ("image_url") REFERENCES "Image" ("image_url"),
    FOREIGN KEY ("project_id") REFERENCES "Project" ("project_id")
);

-- Вставка изображений
INSERT INTO "Image" ("image_url", "format", "size") VALUES
('https://example.com/image1.jpg', 'JPEG', 1024),
('https://example.com/image2.jpg', 'PNG', 2048),
('https://example.com/image3.jpg', 'JPEG', 512);

-- Вставка пользователей
INSERT INTO "User" ("username", "user_image_url", "email", "password", "bio", "contact_info") VALUES
('john_doe', 'https://example.com/john_doe.jpg', 'john.doe@example.com', '12345', 'Photographer and travel enthusiast.', 'john.doe@contact.com'),
('jane_smith', 'https://example.com/jane_smith.jpg', 'jane.smith@example.com', '54321', 'Nature and wildlife photographer.', 'jane.smith@contact.com'),
('alex_brown', 'https://example.com/alex_brown.jpg', 'alex.brown@example.com', '11111', 'Urban and street photography.', 'alex.brown@contact.com');

-- Вставка клубов
INSERT INTO "Club" ("club_image_id", "name", "description", "created_by") VALUES
('https://example.com/club_image1.jpg', 'Travel Photographers', 'A club for travel photography lovers.', 1),
('https://example.com/club_image2.jpg', 'Nature Photography', 'Dedicated to capturing the beauty of nature.', 2);

-- Вставка проектов
INSERT INTO "Project" ("club_id", "name", "description", "start_date", "end_date", "created_by") VALUES
(1, 'Around the World', 'A project to showcase global travel photography.', '2025-01-01', '2025-12-31', 1),
(2, 'Wildlife Wonders', 'A project to capture wildlife moments.', '2025-01-01', '2025-12-31', 2);

-- Вставка участников клуба
INSERT INTO "ClubMember" ("user_id", "club_id", "role") VALUES
(1, 1, 'Member'),
(2, 2, 'Admin'),
(3, 1, 'Member');

-- Вставка участников проекта
INSERT INTO "ProjectMember" ("user_id", "project_id", "role") VALUES
(1, 1, 'Photographer'),
(2, 2, 'Photographer'),
(3, 1, 'Photographer');

-- Вставка пользовательских постов
INSERT INTO "UserPost" ("user_id", "image_url", "caption") VALUES
(1, 'https://example.com/image1.jpg', 'Exploring the streets of Paris!'),
(2, 'https://example.com/image2.jpg', 'A beautiful sunset in the savanna.'),
(3, 'https://example.com/image3.jpg', 'The hustle and bustle of city life.');

-- Вставка постов проекта
INSERT INTO "ProjectPost" ("image_url", "project_id", "caption") VALUES
('https://example.com/image1.jpg', 1, 'Traveling through the ancient streets of Rome.'),
('https://example.com/image2.jpg', 2, 'A majestic lion in the wild.'),
('https://example.com/image3.jpg', 1, 'Cityscapes at dusk.');
