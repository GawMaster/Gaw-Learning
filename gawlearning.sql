-- MySQL dump 10.13  Distrib 8.0.46, for Linux (x86_64)
--
-- Host: localhost    Database: gaw_learning
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `Categories`
--

DROP TABLE IF EXISTS `Categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Categories` (
  `CategoryID` int NOT NULL AUTO_INCREMENT,
  `CategoryName` varchar(100) NOT NULL,
  PRIMARY KEY (`CategoryID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Categories`
--

LOCK TABLES `Categories` WRITE;
/*!40000 ALTER TABLE `Categories` DISABLE KEYS */;
/*!40000 ALTER TABLE `Categories` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Book_Category`
--

DROP TABLE IF EXISTS `Book_Category`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Book_Category` (
  `BookID` int NOT NULL,
  `CategoryID` int NOT NULL,
  PRIMARY KEY (`BookID`,`CategoryID`),
  KEY `CategoryID` (`CategoryID`),
  CONSTRAINT `Book_Category_ibfk_1` FOREIGN KEY (`BookID`) REFERENCES `Books` (`BookID`),
  CONSTRAINT `Book_Category_ibfk_2` FOREIGN KEY (`CategoryID`) REFERENCES `Categories` (`CategoryID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Book_Category`
--

LOCK TABLES `Book_Category` WRITE;
/*!40000 ALTER TABLE `Book_Category` DISABLE KEYS */;
/*!40000 ALTER TABLE `Book_Category` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Book_Downloads`
--

DROP TABLE IF EXISTS `Book_Downloads`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Book_Downloads` (
  `DownloadNumber` int NOT NULL AUTO_INCREMENT,
  `StudentID` int NOT NULL,
  `BookID` int NOT NULL,
  `Downloaded_at` datetime DEFAULT NULL,
  PRIMARY KEY (`DownloadNumber`),
  KEY `StudentID` (`StudentID`),
  KEY `BookID` (`BookID`),
  CONSTRAINT `Book_Downloads_ibfk_1` FOREIGN KEY (`StudentID`) REFERENCES `Students` (`StudentID`),
  CONSTRAINT `Book_Downloads_ibfk_2` FOREIGN KEY (`BookID`) REFERENCES `Books` (`BookID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Book_Downloads`
--

LOCK TABLES `Book_Downloads` WRITE;
/*!40000 ALTER TABLE `Book_Downloads` DISABLE KEYS */;
/*!40000 ALTER TABLE `Book_Downloads` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Books`
--

DROP TABLE IF EXISTS `Books`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Books` (
  `BookID` int NOT NULL AUTO_INCREMENT,
  `Title` varchar(255) NOT NULL,
  `ISBN` varchar(20) DEFAULT NULL,
  `Author` varchar(255) DEFAULT NULL,
  `Description` text,
  `file_path` varchar(512) NOT NULL,
  `cover_image` varchar(512) DEFAULT NULL,
  `uploaded_at` datetime DEFAULT NULL,
  `updated_at` datetime DEFAULT NULL,
  `file_type` varchar(10) DEFAULT NULL,
  `is_indexed` tinyint(1) DEFAULT NULL,
  `indexed_at` datetime DEFAULT NULL,
  PRIMARY KEY (`BookID`),
  UNIQUE KEY `ISBN` (`ISBN`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Books`
--

LOCK TABLES `Books` WRITE;
/*!40000 ALTER TABLE `Books` DISABLE KEYS */;
/*!40000 ALTER TABLE `Books` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Chat_Message`
--

DROP TABLE IF EXISTS `Chat_Message`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Chat_Message` (
  `MessageID` int NOT NULL AUTO_INCREMENT,
  `SessionID` int NOT NULL,
  `Role` varchar(20) NOT NULL,
  `Content` text NOT NULL,
  `timestamp` datetime DEFAULT NULL,
  PRIMARY KEY (`MessageID`),
  KEY `SessionID` (`SessionID`),
  CONSTRAINT `Chat_Message_ibfk_1` FOREIGN KEY (`SessionID`) REFERENCES `Chat_Session` (`SessionID`)
) ENGINE=InnoDB AUTO_INCREMENT=23 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Chat_Message`
--

LOCK TABLES `Chat_Message` WRITE;
/*!40000 ALTER TABLE `Chat_Message` DISABLE KEYS */;
INSERT INTO `Chat_Message` VALUES (1,1,'user','hi','2026-11-17 16:55:01'),(2,1,'assistant','Hello Admin User! I\'m Library AI, here to assist you with any questions or tasks you may have. What can I help you with today?','2026-11-17 16:55:29'),(3,1,'user','what books are there that include about Networking','2026-11-17 16:57:01'),(4,1,'assistant','Based on the SYSTEM CATALOG OVERVIEW, I can see that there is only one book available for AI search:\n\n* \'Corporate Communication Systems Management\' by Wai Yan Soe\n\nThis book is indexed and available for search. However, I couldn\'t find any information on networking books in the catalog. If you\'re looking for recommendations on networking books, I can suggest that you consider the following books from the catalog:\n\n* \'Corporate Communication Systems Management\' by Wai Yan Soe (although it\'s not directly related to networking, it may provide some general information on communication systems that could be relevant to networking)\n* Unfortunately, there are no other books available in the catalog that specifically focus on networking.\n\nIf you\'d like, I can try to suggest some general resources or websites that provide information on networking, but I wouldn\'t be able to provide specific book recommendations without more information.','2026-11-17 16:57:52'),(5,1,'user','Tell me about the book Advanced Database Management Systems','2026-11-17 17:04:24'),(6,1,'assistant','The book \"Advanced Database Management Systems\" is a textbook used in the BSc (Hons) Business Computing and Information Systems program at the University of Central Lancashire. It is a Time Constrained Assignment (TCA) that assesses learning outcomes 1, 2, 3, 4, 5, and 6.\n\nThe book provides information on database management systems, including the Extended ER modeling approach, SQL, and data modeling. It also includes scenarios and questions that require students to apply their knowledge and skills to real-world problems.\n\nIf you\'re looking for more information on the book or want to explore related topics, I recommend checking out the book\'s page numbers in the SYSTEM CATALOG OVERVIEW. Specifically, pages 0-7 contain the relevant information.\n\nIf you have any further questions or need guidance on how to approach the book\'s content, feel free to ask!','2026-11-17 17:05:29'),(7,1,'user','what books are written by wai yan soe','2026-11-17 17:08:33'),(8,1,'assistant','According to the SYSTEM CATALOG OVERVIEW, Wai Yan Soe has written two books that are indexed for AI search:\n\n1. \'Corporate Communication Systems Management\'\n2. \'Advanced Database Management Systems\'\n\nBoth of these books are available for use in your work.','2026-11-17 17:09:15'),(9,1,'user','what book include about database','2026-11-17 17:10:06'),(10,1,'assistant','Based on the provided RELEVANT BOOK EXCERPTS, the book \"Advanced Database Management Systems\" by Wai Yan Soe covers various topics related to database management, including data modeling, relational algebra, and database security.\n\nSpecifically, this book includes information on:\n\n1. Extended ER modeling approach: The book discusses the features of Extended ER modeling approach and how it can be used to make data storage more efficient.\n2. Relational algebra: The book provides an overview of the purpose and workings of relational algebra, as well as its similarities and differences with relational calculus.\n3. Database security: The book explains how SQL can be used to help enforce security on a database, with one example provided.\n\nAdditionally, the book also covers topics such as database design, normalization, and querying, which may be relevant to database management.\n\nIf you\'re looking for more information on these topics, I recommend checking out the book \"Advanced Database Management Systems\" by Wai Yan Soe, which is available in the GAW Learning Hub catalog.','2026-11-17 17:11:45'),(11,1,'user','what page of Advanced Database Management Systems discuss about Database secrity','2026-11-17 17:13:20'),(12,1,'assistant','According to the RELEVANT BOOK EXCERPTS, the page numbers provided for \'Advanced Database Management Systems\' are:\n\n- Page 2\n- Page 4\n- Page 5\n- Page 6\n\nHowever, none of these pages specifically discuss database security.','2026-11-17 17:14:33'),(17,1,'user','what book do you recommend for starters','2026-11-21 16:48:52'),(18,1,'assistant','Based on the current catalog, I would recommend \"The Hitchhiker\'s Guide to the Galaxy\" by Douglas Adams. This book is a classic science fiction comedy that is often considered a great starting point for readers who are new to the genre. It\'s a lighthearted and humorous read that explores themes of adventure, technology, and human nature. The book\'s unique blend of humor, satire, and science fiction elements makes it an excellent choice for readers looking for a fun and engaging introduction to the world of science fiction.','2026-11-21 16:49:33'),(19,1,'user','do you have any books about database','2026-11-21 16:56:49'),(20,1,'assistant','Yes, we have one book about databases in our catalog. The book is titled \"Database Systems: The Complete Book\" by Hector Garcia-Molina, Ivan Martinez, and Jose Valenza. It provides a comprehensive overview of database systems, including data modeling, database design, and query optimization.','2026-11-21 16:57:17'),(21,1,'user','Tell me about the book Advanced Database Management Systems','2026-11-21 17:04:21'),(22,1,'assistant','The book \"Advanced Database Management Systems\" by Wai Yan Soe is a comprehensive resource that covers various aspects of database management systems. It provides in-depth information on topics such as entity-relationship modeling, relational algebra, and data warehousing.\n\nAccording to the book, a distributed database system is one that stores data in multiple physical locations, which can be spread across a network of linked computers or stored in several computers in the same physical place. The book highlights the motivations for implementing a distributed database system, including local autonomy, improved availability and reliability, and scalability for online growth.\n\nThe book also discusses the importance of non-volatile data, which refers to data that remains consistent and unchanged over time, unlike volatile data that changes frequently. It explains how data warehouses can be used to store non-volatile data, but also highlights the challenges and costs associated with implementing a data warehouse, such as high implementation costs, data cleaning and integration complexity, and complexity of ETL (Extract, Transform, Load).\n\nOverall, \"Advanced Database Management Systems\" is a valuable resource for anyone looking to understand the principles and practices of database management systems, including distributed databases, data warehousing, and non-volatile data.','2026-11-21 17:06:12');
/*!40000 ALTER TABLE `Chat_Message` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Chat_Session`
--

DROP TABLE IF EXISTS `Chat_Session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Chat_Session` (
  `SessionID` int NOT NULL AUTO_INCREMENT,
  `StudentID` int NOT NULL,
  `tokens_used` int DEFAULT NULL,
  `Started_at` datetime DEFAULT NULL,
  `Ended_at` datetime DEFAULT NULL,
  PRIMARY KEY (`SessionID`),
  KEY `StudentID` (`StudentID`),
  CONSTRAINT `Chat_Session_ibfk_1` FOREIGN KEY (`StudentID`) REFERENCES `Students` (`StudentID`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Chat_Session`
--

LOCK TABLES `Chat_Session` WRITE;
/*!40000 ALTER TABLE `Chat_Session` DISABLE KEYS */;
INSERT INTO `Chat_Session` VALUES (1,1,0,'2026-11-17 16:55:01',NULL);
/*!40000 ALTER TABLE `Chat_Session` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Students`
--

DROP TABLE IF EXISTS `Students`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Students` (
  `StudentID` int NOT NULL AUTO_INCREMENT,
  `StudentName` varchar(100) NOT NULL,
  `Password` varchar(255) NOT NULL,
  `Email` varchar(120) NOT NULL,
  `Role` varchar(50) DEFAULT NULL,
  `Created_at` datetime DEFAULT NULL,
  `Updated_at` datetime DEFAULT NULL,
  PRIMARY KEY (`StudentID`),
  UNIQUE KEY `Email` (`Email`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Students`
--

LOCK TABLES `Students` WRITE;
/*!40000 ALTER TABLE `Students` DISABLE KEYS */;
INSERT INTO `Students` VALUES (1,'Admin User','scrypt:32768:8:1$eAyKwpFztb7x1HiM$9bb77debc36c7e7fc5f075ca307af01563d390f59e32214244fece7eb15007ee38bf18541978c5165d6f1ce05dbe79e69be43116cdd0205c572d6078ed544265','admin@library.com','admin','2026-08-14 15:46:31','2026-08-14 15:46:31');
/*!40000 ALTER TABLE `Students` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Vector_Chunk`
--

DROP TABLE IF EXISTS `Vector_Chunk`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Vector_Chunk` (
  `ChunkID` int NOT NULL AUTO_INCREMENT,
  `BookID` int NOT NULL,
  `Text` text NOT NULL,
  `Embedding` json DEFAULT NULL,
  `PageNumber` int DEFAULT NULL,
  PRIMARY KEY (`ChunkID`),
  KEY `BookID` (`BookID`),
  CONSTRAINT `Vector_Chunk_ibfk_1` FOREIGN KEY (`BookID`) REFERENCES `Books` (`BookID`)
) ENGINE=InnoDB AUTO_INCREMENT=67 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Vector_Chunk`
--

LOCK TABLES `Vector_Chunk` WRITE;
/*!40000 ALTER TABLE `Vector_Chunk` DISABLE KEYS */;
/*!40000 ALTER TABLE `Vector_Chunk` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `alembic_version`
--

DROP TABLE IF EXISTS `alembic_version`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `alembic_version`
--

LOCK TABLES `alembic_version` WRITE;
/*!40000 ALTER TABLE `alembic_version` DISABLE KEYS */;
INSERT INTO `alembic_version` VALUES ('ef35c3852d25');
/*!40000 ALTER TABLE `alembic_version` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-11-21 18:00:21
