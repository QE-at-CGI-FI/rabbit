# Exercise: What does the rabbit return?

An exploratory API testing exercise in two parts. There is no specification. You learn what the application does by working with it, and then you decide where testing effort is worth spending.

> You get information through **reference** (someone writes it down authoritatively), **inference** (you discover patterns yourself), or **conference** (someone tells you). Here there is no reference, so turn up inference.

## Where to start

| What | Where |
| --- | --- |
| UI | <https://api-production-d3790.up.railway.app/rabbit-ui> |
| API | <https://api-production-d3790.up.railway.app> (needs an `X-API-Key` header; ask the facilitator for the key) |
| API docs | <https://api-production-d3790.up.railway.app/docs> |

You can also run everything locally with `docker compose up --build`. See [README.md](README.md) for that and for the list of suggested tools.

**Before Part 1, don't read the source code or the rest of the README.** Both give away answers you're meant to find yourself.

---

## Part 1: Figure out the functionality from the outside

Treat the application as a black box and analyse it through its **inputs**, not through individual requests. A request is just one combination of input values. If you think in requests, you end up with a list of examples. If you think in inputs, you end up with a model of the system.

An input is anything you can vary that might change what you get back. The obvious one is the value you type in, but there are more: the credentials, the headers, the path, the HTTP method, the format of the value, the channel you use (UI or API), and the environment (local or deployed).

### Part 1: What to do

1. Get one successful response. That's your starting point, not your result.
2. **List the inputs.** Write down everything you can vary. Expect the list to grow as you go.
3. **Vary one input at a time** while you keep the others fixed, and record what comes back.
4. For each input, **find its classes and boundaries**: which values behave the same, where the behaviour changes, and what happens just before and just after each change. Include invalid values, missing values, and odd types and formats.
5. Look for a pattern in the outputs. Form a hypothesis about what the rabbit computes, and try to falsify it.
6. **Combine inputs** once you understand them one at a time. Does the UI behave the same as the API? Does local behave the same as deployed?

### Part 1: Questions to guide you

- What are all the inputs? Which ones did you notice only later?
- For each input, what are its valid and invalid classes, and where are the boundaries between them?
- What is the output, and is there a rule that connects it to the input value?
- Which inputs produce errors, and which status codes do those errors use? Do the error messages help you?
- Is there anything you would call a bug? Is there anything that's surprising but maybe intended?
- How confident are you in your model, and what would raise your confidence?

### Part 1: What to produce

- An **input catalogue**: each input, its classes and boundaries, and what the system does for each class.
- A short **description of the functionality** in your own words, as if you were writing the spec that's missing.
- A **list of observations**: bugs, questions and surprises, each with the input values that show it.
- Optionally, **automated checks** that capture what you learned. Use any tool you like (Bruno, pytest, REST Client, Schemathesis, and so on).

---

## Part 2: Describe the architecture and decide where to focus testing

Now take your input catalogue and look at the system as a whole.

### Part 2: What to do

1. **Sketch the architecture.** Name the layers or components the system is built from and how a request travels through them. Use your input catalogue: each input is handled somewhere, and following it tells you which layers exist. Once you've written your own sketch, you may also look at the repository (Dockerfiles, `docker-compose.yml`, source code) to check and refine it.
2. **Assign risks to each layer.** For each one, ask what could go wrong there that couldn't go wrong anywhere else.
3. **Propose a testing focus.** Decide where you would put your testing effort, both exploratory testing and the automated tests you'd leave behind, and **explain why**.

### Part 2: Questions to guide you

- How many layers did you find? Did any appear only after you looked at the code or the deployment?
- Which layer handles each of your inputs? Which of your Part 1 findings belongs to which layer?
- Are there inputs you can't vary from the outside, such as the operating system, browser, container or hosting setup?
- Which risks depend on the environment (operating system, browser, container, hosting) rather than on the code?
- Which layer is cheapest to test, and which is most valuable to test? Are they the same layer?
- If you could keep only five automated tests, where would they go?
- What would you deliberately *not* test, and why is that acceptable?

### Part 2: What to produce

- An **architecture sketch**: a diagram or a list of layers and the connections between them.
- A **risk map**: the main risks of each layer.
- A **testing focus proposal**: where to test, with which kind of test, and the **reasoning** behind each choice. The reasoning matters more than the choice itself.

---

## Debrief

Compare your results with other participants:

- Did everyone end up with the same model of the functionality? Where did your models differ, and why?
- Did anyone find layers or risks that others missed?
- Did seeing the architecture change your view of which Part 1 findings matter?
- Would you now write your automated tests differently from how you started?

The facilitator can use the "Bugs and insights" section of [README.md](README.md) to guide the discussion.
