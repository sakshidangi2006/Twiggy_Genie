# AI Usage Disclosure — Twiggy Genie

## 1. Purpose

AI tools were used during the development of Twiggy Genie as engineering assistance for planning, implementation, debugging, and documentation.

The goal was to build an AI-powered food ordering application while understanding and reviewing the generated solutions.

## 2. AI Tools Used

| Tool | Usage |
|---|---|
| ChatGPT | Architecture planning, implementation guidance, debugging, code review, and documentation |
| Google Gemini API | Natural-language understanding and AI-agent functionality within the application |

## 3. Areas Where AI Assistance Was Used

### Architecture and Planning

AI assistance was used to:

- Plan the application architecture.
- Break the project into frontend, backend, database, and MCP components.
- Identify API responsibilities.
- Plan the interaction between the AI agent and application tools.

### Backend Development

AI assistance supported work involving:

- FastAPI route organization.
- Pydantic schemas and validation.
- SQLAlchemy models and database operations.
- Authentication and request handling.
- Cart and order workflows.
- Error handling and debugging.

### AI Agent and MCP Integration

AI assistance supported:

- Designing the conversational agent workflow.
- Structuring the agent's system instructions.
- Connecting the agent with MCP tools.
- Handling tool calls and responses.
- Designing confirmation-based order placement.
- Thinking through dietary and allergen guardrails.

### Frontend Development

AI assistance supported:

- React component organization.
- API integration.
- Restaurant and menu discovery flows.
- Cart and order interfaces.
- UI debugging and improvements.

### Testing and Documentation

AI assistance was used to:

- Identify potential edge cases.
- Review implementation logic.
- Prepare test scenarios.
- Draft README and architecture documentation.

## 4. Human Responsibility

AI-generated suggestions and code were reviewed and adapted during development.

The developer remains responsible for:

- Understanding the application code.
- Verifying implementation behavior.
- Testing API and frontend integration.
- Protecting credentials and user data.
- Ensuring that order operations are safe.
- Reviewing generated documentation for accuracy.

AI assistance does not replace application testing or security review.

## 5. Transparency

Google Gemini is used as part of the application's AI functionality. ChatGPT was used as a development assistant.

No evaluation scores, performance claims, or testing results are included here unless they have been independently obtained from actual project runs.

## 6. Responsible AI Considerations

Twiggy Genie is designed to:

- Validate dietary and allergen constraints on the backend.
- Avoid placing orders without explicit user confirmation.
- Treat restaurant-provided content as untrusted data.
- Keep API keys and authentication secrets outside the public repository.

AI-generated recommendations should not override backend validation and safety checks.

## 7. Declaration

This project was developed with AI-assisted engineering support. The developer is responsible for the final implementation, integration, verification, and submitted work.