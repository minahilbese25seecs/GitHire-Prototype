USE githire;
INSERT INTO skills_catalog (skill_name, category) VALUES
('Python','Language'),('JavaScript','Language'),('TypeScript','Language'),
('Java','Language'),('PHP','Language'),('Go','Language'),('C#','Language'),
('HTML','Language'),('CSS','Language'),('SQL','Language'),
('React','Frontend'),('Next.js','Frontend'),('Vue','Frontend'),
('Angular','Frontend'),('Tailwind CSS','Frontend'),
('FastAPI','Backend'),('Django','Backend'),('Flask','Backend'),
('Express','Backend'),('Spring Boot','Backend'),
('MySQL','Database'),('SQLAlchemy','Database'),('Prisma','Database'),
('Mongoose','Database'),('SQL schema','Database'),
('Automated tests','Testing'),('Pytest','Testing'),('Jest','Testing'),
('Docker','DevOps'),('Docker Compose','DevOps'),('GitHub Actions','DevOps')
ON DUPLICATE KEY UPDATE category=VALUES(category);
