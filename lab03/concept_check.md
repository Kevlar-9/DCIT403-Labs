# Lab 3: Percepts and Actions as Tools: Function Calling and MCP: Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. List one advantage and one disadvantage of native function calling compared with the Lab 2 text protocol.

_Your answer:_ An advantage is that native function calling gives the program structured tool names and arguments, which are easier to parse reliably than text formatted using the Lab 2 protocol. A disadvantage is that it depends on model/API support for that calling format, whereas a text protocol can work with a plain text response.


## Q2. In MCP, what is the difference between a tool and a resource? Give a pharmacy example of each.

_Your answer:_ An MCP tool is an operation the client can ask the server to perform; for example, `check_stock` searches the pharmacy inventory. A resource is data the client can read as context; for example, a pharmacy stock catalogue or a particular item's stock record.


## Q3. Why should `record_sale` check the quantity even though the system prompt already says "never oversell"?

_Your answer:_ The system prompt guides the model but does not enforce the rule: it can misunderstand, make an invalid tool call, or be manipulated. `record_sale` must validate the requested quantity against the current stock at the point of action so an incorrect request cannot oversell or corrupt inventory.


## Q4. Which messages in the worked example are percepts?

_Your answer:_ The user's messages and the tool's returned observations (such as the stock lookup result) are percepts: they provide information received from the user or environment. The assistant's tool-call messages are actions, and its final reply is not a percept.

