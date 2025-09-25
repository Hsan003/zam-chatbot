Customizable Chatbot Platform
Overview
This project delivers a fully configurable chatbot engine driven entirely by YAML files. It supports:

Dynamic function calling (tools) integration
Retrieval Augmented Generation (RAG) for knowledge retrieval
Memory management
Test environment with mocked tools and RAG responses
Live configuration reloads
Objectives
Define a clear, extensible YAML schema for all chatbot behavior
Enable easy integration and toggling of external tools via function calling
Incorporate RAG to enhance responses with domain-specific knowledge
Provide memory features for context-aware conversations
Support a test mode to validate scenarios with mock data
Offer CLI utilities for running and testing the chatbot
Log, monitor, and trace all major operations for observability
A typical chatbot YAML file includes:

chatbot_id: support-bot
system_prompt: You are a helpful assistant for customer support
temperature: 0.7

tools:
  - name: get_weather
    enabled: true
  - name: lookup_product
    enabled: true

rag:
  enabled: true
  index_path: ./data/index.faiss

memory:
  enabled: true
  window_size: 10

test_env:
  enabled: true
  mock_tools:
    get_weather:
      input:
        location: Paris
      response:
        temperature: 22°C
        condition: Sunny
  mock_rag:
    query: What is the return policy?
    context: Our return policy allows returns within 30 days of purchase.
  scenarios:
    - user: What’s the weather like in Paris?
      expected_bot: The weather in Paris is 22°C and sunny.
I already implemented the upload of the file to the azure blob storage and manipulate the files (extract text, chunk text, vectorize and save to pinecone). To complete the rag module, i want that the bot generate from a certain number of files questions and then respond to them using different configurations(configuration for yaml: descriped in the picture below)
I am using python and fastapi