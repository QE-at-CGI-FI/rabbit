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

Treat the application as a black box. Send it inputs, watch the outputs, and build a model of what it does.

### Part 1: What to do

1. Get one successful response. That's your first data point.
2. Vary the input in a systematic way and record what comes back.
3. Look for a pattern. Then form a hypothesis about what the rabbit computes, and try to falsify it.
4. Find the edges: the smallest and largest valid inputs, invalid inputs, missing or wrong credentials, and odd types and formats.
5. Compare channels. Does the UI behave the same as the API? Does local behave the same as deployed?

### Part 1: Questions to guide you

- What is the input, and what is the output? Is there a rule that connects them?
- Where does the behaviour change? What happens just before and just after each change?
- Which responses are errors, and which status codes do they use? Do the error messages help you?
- Is there anything you would call a bug? Is there anything that's surprising but maybe intended?
- How confident are you in your model, and what would raise your confidence?

### Part 1: What to produce

- A short **description of the functionality** in your own words, as if you were writing the spec that's missing.
- A **list of observations**: bugs, questions and surprises, each with the request that shows it.
- Optionally, **automated checks** that capture what you learned. Use any tool you like (Bruno, pytest, REST Client, Schemathesis, and so on).

---

## Part 2: Describe the architecture and decide where to focus testing

Now step back from individual requests and look at the system as a whole.

### Part 2: What to do

1. **Sketch the architecture.** Name the layers or components the system is built from and how a request travels through them. Use what you saw in Part 1. Once you've written your own sketch, you may also look at the repository (Dockerfiles, `docker-compose.yml`, source code) to check and refine it.
2. **Assign risks to each layer.** For each one, ask what could go wrong there that couldn't go wrong anywhere else.
3. **Propose a testing focus.** Decide where you would put your testing effort, both exploratory testing and the automated tests you'd leave behind, and **explain why**.

### Part 2: Questions to guide you

- How many layers did you find? Did any appear only after you looked at the code or the deployment?
- Which of your Part 1 findings belongs to which layer?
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
