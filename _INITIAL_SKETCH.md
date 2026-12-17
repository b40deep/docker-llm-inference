LLM RULES:
- execute only the latest updates at the bottom
- updates are separated by `---` or similar pattern.
- where review is required, do not edit or generate code changes. only review and await the next instruction.
- if an llm is to edit this file, its edits should start with [llm] ...
- css framework is [BS6](/app/docs/bootstrap-llms-full.txt) strictly.

# for the pw page

---
text: tekamu password
input: pw input [focus defaults here so i can type as soon as the page loads]
btn: yingila
---

# for the main inference page

- overall entire page must not have scroll at all. all elements must fit within the vertical space and have individual scroll bars where needed.
- proportions given are out of 20 e.g., navbar: 1/20

---
navbar: 1/20
    - left
        - app name: chapatiGPT
    - right
        - checkbox: use past responses
        - pill: inference status
        - btn: logout
main content:
    - row 1/20
        - small label: previous results
        - btn: clear results
    - row remainder/20
        - [display prev results here]
        - don't autospace. keep same space whether 2 results or 200.
        - use scrollbar when needed.
    - row 2/20, expanding to 10 max
        - text input for the prompt: [same placeholder as current]


---

UI Idea 2:
the layout to implement:

under the section, create a div that has side scrolling 
it will hold cards that scroll sideways.
one card already exists in the code. the card that has the input and results display. 
get every QnA and create a card for it; card header has the Qn, card footer has the response
cards move from left to right in order of oldest to newest.

for the input card [will be the default card seen and focussed on]
the input will be at the top as I've edited it in the html.
then the response will be at the bottom, in the card body.

---

UI Idea 2:
the layout to implement:

cards still remain intact
change the inference card thus:
in the body section, 
- move the form for the prompt input to come just below
- then the horizontal scrollable section of results cards as before
- every time a prompt is sent, a card is created with its response. 
- that latest card should always be in focus on first / subsequent page loads
- whenever a new qna is added tot he scroll list, let it be the focus.


---

New tab which will be the first tab: Model selector:
the layout to implement:

- radio buttons for each model
- i select a model and it loads that model in the backend llm calls so that when I return to the UI tabs, that model is being used.
- add another identical badge next to `inference badge` that shows the model in use and updates as the model changes.

Here are the models:
- gpt-5.6-terra
- gpt-6-astra
- DeepSeek-V4-Pro
- gpt-5.5


---

Add a btn next to the prompt box.
- the btn should have the 🔍 emoji only. no text. 
- side by side, with the btn taking small space. maybe 1/12 if on grid


---


review the code for mobile screens.
list changes based on docs.


---


New feature:
- document upload. display plan for implementing. then ask for permission to execute/edit.
- doc formats
    - md, txt, json
    - docx, xlsx, csv
    - pdf


---


- when the query is submitted
    create a card for it immediately and add the query there with any uploaded docs in text form like [test.txt]
    on the Answer / results display, show a BS6 spinner with the word `Searching...`
    then when the response is returned, replace the above with the response.


---


for idea 2
3 cards fit into view with a little bit of another to show that a person can scroll to see the past.
I want the latest card to take up twice that space, so it's 2 cards in view, with the little bit too.


---



