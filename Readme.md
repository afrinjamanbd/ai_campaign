# Chatbot Architecture

## Overview

This project implements a scalable chatbot system with real-time websocket communication, streaming data processing, and multiple data source integrations to create campaign 
## Architecture Diagram

![Architecture Diagram](./AI_campaign.png)

## Architecture Components

### Frontend Layer
- **Frontend Chatbot**: Web-based chat interface for user interactions
- **Communication**: Websocket connections for real-time bidirectional communication

### Backend Layer
- **Backend API**: Central API service handling websocket requests and orchestrating data flow
- **Data Streaming**: Three parallel streaming pipelines processing data from different sources

### Data Processing Pipeline

#### Stream Processing
The system utilizes three independent streaming data sources:
1. **Data Source 3**: Streams data to the first processing unit
2. **Data Source 2**: Streams data to the second processing unit  
3. **Data Source 1**: Streams data to the third processing unit

All streams are processed and aggregated through Lambda functions for efficient serverless computing.

#### Lambda Consumer
- **Function**: Aggregates and processes data from all three streaming sources
- **Outputs**: 
  - Campaign data stored in RDS (Relational Database Service)
  - Source data and metadata stored in Redis in-memory database
  - Updates websocket request metadata

### Storage Layer

#### Redis In-Memory Database
- Stores real-time data source information
- Maintains websocket request metadata
- Provides fast data retrieval for active sessions

#### RDS (Relational Database Service)
- Stores structured campaign data
- Connected to Data Processor Consumer for further processing

#### S3 Replica Storage
- Backup storage for processed data in parquet format
- Long-term data persistence

### Additional Components

#### Data Processor Consumer
- Consumes data from RDS
- Processes and stores campaign data in S3 Replica Storage

#### ECR (Elastic Container Registry)
- Stores consumer image containers
- Manages containerized microservices

## Current Status

### ✅ Completed Components
- Frontend chatbot interface
- Websocket infrastructure
- Backend API setup
- Streaming data pipelines (3 sources)
- Lambda consumer implementation
- Redis in-memory database
- RDS integration
- S3 storage setup
- ECR container registry

### 🚧 Work in Progress
- **Connection between Backend API and Lambda Consumer**: Currently being implemented to complete the end-to-end data flow

## Data Flow

1. User interacts with Frontend Chatbot
2. Messages sent via websocket to Backend API
3. Backend API triggers streaming from three data sources
4. Lambda Consumer aggregates streamed data
5. Processed data stored in Redis (metadata) and RDS (campaign data)
6. Data Processor Consumer reads from RDS and archives to S3
7. Websocket responses sent back to Frontend Chatbot with updated metadata

## Technology Stack

- **Frontend**: Web-based chatbot interface
- **Backend**: Websocket-enabled API server
- **Streaming**: Real-time data streaming from multiple sources
- **Serverless**: AWS Lambda functions
- **Databases**: Redis (in-memory), RDS (relational)
- **Storage**: Amazon S3
- **Containerization**: AWS ECR
- **Infrastructure**: AWS managed services

## Setup Instructions

* As this entire project is in progress we can only execute chat_app with api app
* Please follow the readme in the corresponding app for details setup instruction