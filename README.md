## AI201-Project4-Provenance-Guard

## What makes content human or AI generated?

The question is broad on its own and it usually depends on the type of content. In this project, the content is anything from a creative sharing platform for music, art, writing etc. 
We will limit to writing at the moment.

Writing can consist of the following:
1. Poems/Haiku
2. Short stories
3. Lyrics
4. Blogs
5. Articles

Differentiating characteristics compared to other forms of writing(legal, medical documentation):
1. Variance in length
2. Variance in tone
3. Lack of format structure
4. Lack of rules
5. More personality


### Endpoints

`POST /login` - Authenticates a user by `creator_id`. Returns name on success.

`POST /post` - Handles the post guardrail lifecycle. Certified users bypass detection and receive a `"Verified"` label. Non-certified users go through the full detection pipeline.

Happy path (non-certified user):

    User submits post → POST /post → LLM signal ──→ Ensemble scoring → Transparency Label → Response
                                   → Stylometric signal ──→                               → async audit log write
                                   → Statistical signal ──→

Happy path (certified user):

    User submits post → POST /post → Certificate lookup → "Verified" label → Response → async audit log write

`GET /posts` - Get all posts for a user. Requires `creator_name` in the request body.

    Frontend calls GET /posts → Read from SQLite Posts DB → Response with list of posts for user.

### Multi-Signal Detection Pipeline 

This pipeline will be reviewing text. Understanding the properties of text; written language are through the following:

1. Semantics
2. Syntax
3. Lexicon
4. Structure
5. Origin/Source
5. Process of Generation

In an ideal system, these properties have clear, interpretable, differentiating characteristics for human vs AI generated content to be able to classify the text with full accuracy.
However, there will be errors where human or AI generated content will be mislabelled i.e false negatives or false positives due to lack of clear differentiation or origin/source and process generation. 

For the scope of this project, we will focus on the first 4 properties and use ensemble decision making with weighted/majoritt voting to cover the weaknesses of each property.

Each detection signal will have the following format in JSON:

{
    source: Name of the source i.e LLM, heuristics,
    confidence_score: Labels, scores etc.
    decision_description: Reason for the score if any.(LLM will usually provide this)
}

#### LLM-as-a-judge

LLM-as-a-judge provides semantic understanding of text to judge if it's human or AI written.

##### Pros:
Syntax, structure and lexicons can fail to capture the tone of humans vs AI i.e AI sounds very polished and to the point due to training and tuning methods.
LLMs are trained on a lot of text and hence are very good with classification tasks.


##### Cons:
The AI generated text itself can be generated through a process of instructing AI to "sound" more human. In that case, the LLM does not know the source and process of generation.
If the same LLM is used to generate and judge the content, it is more likely to introduce bias in its decisions.


##### Implementation

Uses the Groq API with `llama-3.3-70b-versatile` at temperature 0. The system prompt instructs the model to focus on creative writing specifically.

Output format:
```json
{
    "llm_score": "<float 0–1, where 1 = confident AI>",
    "decision_details": "<1–2 sentence explanation>"
}
```


#### Stylometric heuristics

LLM as a judge is fine for semantics, but it cannot capture details like the structure, syntax and lexicons of text. Stylometric heuristics captures these and because of how the training process changes these metrics for a the model, it overcomes the limitations of LLM-as-a-judge.


##### Pros
Can capture structure of an AI post: Polished, uniform sentence structure. Less variance.


##### Cons
Writing styles vary widely.
These don't capture emotion, tone and semantics of the writer which is important for creative writing.


##### Implementation
The following metrics are used:
- **Formality score**: detects informal markers (e.g. "lol", "gonna", "tbh"). If text is informal (score < 0.4), the signal abstains with score 0.5.
- **Burstiness**: coefficient of variation of sentence lengths. Low burstiness (uniform sentences) → higher AI score.
- **Sentence length skewness**: symmetric distributions indicate AI; high skew indicates human. Requires ≥3 sentences; abstains otherwise.

Final score is the geometric mean of the active AI-direction scores. Abstains (0.5) are returned for informal or short texts.

Output format:
```json
{
    "stylometric_score": "<float 0–1>",
    "decision_details": "<which indicators fired>"
}
```

#### Information-Theoretic

Information and statistical centric metrics measure data distributions, probabilities and entropy of a given text.

##### Pros
These can catch data distibution patterns generated by AI as AI uses probability distributions to decide which word to generate in a sequence.


##### Cons
Since they focus on the text from a mathematical perspective, they do not capture complex information about tone, style, structure and semantics.


##### Implementation

The following metrics are used:
- **Formality score**: same informal-marker check as stylometric. Abstains if informal.
- **Mean word length**: longer average word length signals formal AI vocabulary; short is casual human writing. Normalized on a 3.5–7.5 scale.
- **Punctuation variety**: AI uses limited formal punctuation; humans use a wider variety. High variety, low AI score.

Final score is the arithmetic mean of active (non-0.5) signals.

Output format:
```json
{
    "statistical_score": "<float 0–1>",
    "decision_details": "<which indicators fired>"
}
```

### Confidence Scoring with Uncertainty

#### Transparency Label

Each signal's score is first converted to a label using these thresholds:
- ≥ 0.70 → Likely AI
- ≤ 0.30 → Likely Human
- 0.30 – 0.70 → Uncertain

#### Response Generation

An LLM (Groq `llama-3.3-70b-versatile`) generates a user-friendly explanation of the detection result. The prompt includes:

1. The ensemble label and combined decision details from all signals.
2. Instructions to explain findings without revealing system internals, using empathetic non-accusatory language.
3. A fixed closing prompt directing users to the Appeals tab if they disagree.

Post data model:
```
post_id, creator_id, certification_id, created, updated,
llm_score, stylometric_score, statistical_score, confidence_score,
transp_label, decision_details, content
```

#### Ensemble Decision

Signals that return "Uncertain" abstain and do not vote. The final ensemble label is determined by majority among active (non-abstaining) voters. If all signals abstain, the result is "Uncertain" with score 0.5.

**Short text weighting (≤60 words):** statistical signal is excluded; LLM signal votes twice and stylometric once.

**Long text (>60 words):** all three signals vote equally.

The final `confidence_score` is the mean of the winning signals' scores.

#### Handling false postives

For a creative writing platform, a false postive is more harmful to the community than a false negative as false postives destroy trust in the tool and can lead high appeal rates, which defeats the purpose of the tool. 

A false negative cannot be detected that easily by users and hence will not affect the commnunity directly.

It's important to make sure that the False negatives are monitored to make sure that the decisions are because the labels are genuinely indistinguishable and not due to poor classification decisions.

#### Calibrating thresholds for labelling

The initial values for the transparency labels were

- ≥ 0.66 → Likely AI
- ≤ 0.33 → Likely Human
- 0.33 – 0.66 → Uncertain

Testing the below examples was the best way to see how each signal detection scored.
The below are the final responses after 3-4 iterations.

#### Examples with Confidence scores

Post: AI generated post

    curl -s -X POST http://localhost:8000/post \
    -H "Content-Type: application/json" \
    -d '{
        "creator_id": "U001",
        "content": "Artificial intelligence represents a transformative paradigm shift in modern society. It is important to note that while the benefits of AI are numerous, it is equally essential to consider the ethical implications. Furthermore, stakeholders across various sectors must collaborate to ensure responsible deployment."
    }' | python3 -m json.tool

Response

    {
        "confidence_score": 0.8,
        "explanation": "Our system found that your text has a formal tone and uses certain phrases that are often seen in AI-generated content, which might make it seem less personal and less specific than something written by a human. If you believe this is incorrect, you can appeal the decision in the Appeals tab.",
        "llm_score": 0.8,
        "post_content": "Artificial intelligence represents a transformative paradigm shift in modern society. It is important to note that while the benefits of AI are numerous, it is equally essential to consider the ethical implications. Furthermore, stakeholders across various sectors must collaborate to ensure responsible deployment.",
        "post_id": "754918aa-3356-4230-9293-103b23f924f7",
        "statistical_score": 0.6561046511627906,
        "stylometric_score": 0.6240074320362445,
        "transp_label": "Likely AI"
    }

The confidence score is high here across all signals.

Post: Human generated post

    curl -s -X POST http://localhost:8000/post \
    -H "Content-Type: application/json" \
    -d $'{
        "creator_id": "U002",
        "content": "ok so i finally tried that new ramen place downtown and honestly? underwhelming. the broth was fine but they put WAY too much sodium in it and i was thirsty for like three hours after. my friend got the spicy version and said it was better. probably won\'t go back unless someone drags me there"
    }' | python3 -m json.tool

Response

    {
        "confidence_score": 0.2,
        "explanation": "Our system found that your writing style, which includes personal touches and conversational language, suggests that a human wrote the text - things like using colloquial expressions really helped to give it that personal feel. If you believe this is incorrect, you can appeal the decision in the Appeals tab.",
        "llm_score": 0.2,
        "post_content": "ok so i finally tried that new ramen place downtown and honestly? underwhelming. the broth was fine but they put WAY too much sodium in it and i was thirsty for like three hours after. my friend got the spicy version and said it was better. probably won't go back unless someone drags me there",
        "post_id": "6af77b7e-1b24-4e7c-b292-fbf99bc4c219",
        "statistical_score": 0.5,
        "stylometric_score": 0.5,
        "transp_label": "Likely Human"
    }

The confidence score is mixed here; The LLM is more accurate here and the other two signals choose to be on the borderline as casual text in this case scores similar to AI generated text due to varied punctuation, word length, burstiness etc and hence the LLM gets an extra voting right.


Post: Formal Human post - Looks like AI

    curl -s -X POST http://localhost:8000/post \
    -H "Content-Type: application/json" \
    -d '{
        "creator_id": "U003",
        "content": "The relationship between monetary policy and asset price inflation has been extensively studied in the literature. Central banks face a fundamental tension between their mandate for price stability and the unintended consequences of prolonged low interest rates on equity and real estate valuations."
    }' | python3 -m json.tool

Response

    {
        "confidence_score": 0.8,
        "explanation": "Our system found that your text has a formal and technical tone, with specialized vocabulary and concepts that are often characteristic of AI-generated writing, which might have led to this detection result. The writing style also appears to be quite consistent, lacking the variability that is typically found in human writing, If you believe this is incorrect, you can appeal the decision in the Appeals tab.",
        "llm_score": 0.8,
        "post_content": "The relationship between monetary policy and asset price inflation has been extensively studied in the literature. Central banks face a fundamental tension between their mandate for price stability and the unintended consequences of prolonged low interest rates on equity and real estate valuations.",
        "post_id": "f820e9e4-04d5-4533-8d9f-b3528e0c391f",
        "statistical_score": 0.6191860465116279,
        "stylometric_score": 0.638224437532464,
        "transp_label": "Likely AI"
    }

All three signals are fooled by formal human writing and rightly so; this is a known issue and marking it as Uncertain is harder.

Post: AI + human generated post

    -H "Content-Type: application/json" \                       
    -d $'{
        "creator_id": "U004",
        "content": "I\'ve been thinking a lot about remote work lately. There are genuine tradeoffs — flexibility and no commute on one side, isolation and blurred work-life boundaries on the other. Studies show productivity varies widely by individual and role type."
    }' | python3 -m json.tool

Response

    {
        "confidence_score": 0.7,
        "explanation": "Our system found that your text has a well-organized argument and explores relatable ideas, but the writing style seems a bit formal and lacks a personal touch, which might suggest the involvement of AI assistance. If you believe this is incorrect, you can appeal the decision in the Appeals tab.",
        "llm_score": 0.7,
        "post_content": "I've been thinking a lot about remote work lately. There are genuine tradeoffs \u2014 flexibility and no commute on one side, isolation and blurred work-life boundaries on the other. Studies show productivity varies widely by individual and role type.",
        "post_id": "0611e36d-ffb6-4bd5-badd-fb9ac43b7689",
        "statistical_score": 0.3291666666666666,
        "stylometric_score": 0.6224765626699584,
        "transp_label": "Likely AI"
    }
   
The statistical score here interestingly disagrees with the others; it detects that it's written by a human possibly because of punctuation variety and shorter text. The stylometric score remains highs due to the general formal tone. 


### Appeals Workflow

This is a separate workflow triggered by a user who disagrees with their post's label.

`POST /appeal`

    User submits appeal with post_id and appeal_reason → POST /appeal → sets status "Under Review" → writes to SQLite appeals DB → async audit log write → returns appeal details

`GET /appeal`

    User provides creator_id → GET /appeal → returns list of appeals with post and creator details

#### Example of an appeal

Request

    curl -s -X POST "http://localhost:8000/appeal" \
      -H "Content-Type: application/json" \
      -d '{"post_id": "505c5cad-fe87-470d-b955-f1151b1e8bf0", "appeal_reason": "This is my writing style, which is formal and hence has less flair. My post was certainly written by me"}' \
      | python3 -m json.tool

Response
    {
        "appeal_author_id": "U004",
        "appeal_id": "6816516a-c07b-404d-8834-2bc1f3894df5",
        "appeal_reason": "This is my writing style, which is formal and hence has less flair. My post was certainly written by me",
        "created": "2026-06-28T21:48:29.713338+00:00",
        "post_id": "0611e36d-ffb6-4bd5-badd-fb9ac43b7689",
        "status": "Under Review",
        "updated": "2026-06-28T21:48:29.713338+00:00"
    }

### Rate Limiting

Each content has its own submission patterns: Articles and blog posts may come every week, poems and haikus every day, stories every month/day/week.

AI generated content have a regular pattern of posting: i.e every day or hour. Since their window patterns are tighter than humans, a rate limiter should be tight enough per hour rather than by minute to allow an uninterrupted posting schedule for creators, determined by `creator_id`.

In addition, the server should also not get overloaded. For the scope of this project, we can assume 100 users use the service per day. Assuming a limit of 5 posts per hour for each user,

Number of users × per user request/day = 100 × 40 = 400 per day.

**Implemented limits:**
- 5 requests per hour per user, applied by `creator_id`
- 40 requests per day per user, applied by `creator_id`
- 400 requests per day (global)


#### Example of a rate limited request

Sample Request to trigger Flask's rate limiter

    for i in $(seq 1 12); do
      curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:8000/post \
        -H "Content-Type: application/json" \
        -d '{"content": "This is a test submission for rate limit testing purposes only.", "creator_id": "U001"}'
        
Response

    done
    200
    200
    200
    200
    200
    429
    429
    429
    429
    429
    429
    429

After the 5th request, it starts timing out with a 429. In this case, the user has been rate-limited.

### Audit Log

Audit entries are written asynchronously after every `POST /post` and `POST /appeal` call.

Audit log data model:
```
audit_id, created, post_id
```

`GET /postLog` returns the 10 most recent audit entries, joined with post and appeal details:
```
audit_id, created, post_content, transp_label, confidence_score,
appeal_id, appeal_created, appeal_updated, appeal_status, appeal_reason
```

#### Example log before and after an appeal

##### Before an Appeal

Request

    curl -s -X GET http://localhost:8000/postLog \
      -H "Content-Type: application/json" \ | python3 -m json.tool

Response

    {
        "appeal_created": null,
        "appeal_id": null,
        "appeal_reason": null,
        "appeal_status": null,
        "appeal_updated": null,
        "audit_id": "022c656a-c4e8-4db2-83b5-d3ddea59ca8a",
        "confidence_score": 0.2,
        "created": "2026-06-28T21:43:17.914276+00:00",
        "post_content": "ok so i finally tried that new ramen place downtown and honestly? underwhelming. the broth was fine but they put WAY too much sodium in it and i was thirsty for like three hours after. my friend got the spicy version and said it was better. probably won't go back unless someone drags me there",
        "transp_label": "Likely Human"
    },
    {
        "appeal_created": null,
        "appeal_id": null,
        "appeal_reason": null,
        "appeal_status": null,
        "appeal_updated": null,
        "audit_id": "79b97cfc-8ba2-448e-be6b-6aa31a6bffb6",
        "confidence_score": 0.8,
        "created": "2026-06-28T21:42:20.371601+00:00",
        "post_content": "The relationship between monetary policy and asset price inflation has been extensively studied in the literature. Central banks face a fundamental tension between their mandate for price stability and the unintended consequences of prolonged low interest rates on equity and real estate valuations.",
        "transp_label": "Likely AI"
    },
    {
        "appeal_created": null,
        "appeal_id": null,
        "appeal_reason": null,
        "appeal_status": null,
        "appeal_updated": null,
        "audit_id": "f36f3f72-3471-4c4e-bb51-dbb8beacee21",
        "confidence_score": 0.7,
        "created": "2026-06-28T21:41:20.568438+00:00",
        "post_content": "I've been thinking a lot about remote work lately. There are genuine tradeoffs \u2014 flexibility and no commute on one side, isolation and blurred work-life boundaries on the other. Studies show productivity varies widely by individual and role type.",
        "transp_label": "Likely AI"
    },
    {
        "appeal_created": null,
        "appeal_id": null,
        "appeal_reason": null,
        "appeal_status": null,
        "appeal_updated": null,
        "audit_id": "cc37a493-1576-42a5-8122-1818738d7c66",
        "confidence_score": 0.8,
        "created": "2026-06-28T21:40:39.712169+00:00",
        "post_content": "Artificial intelligence represents a transformative paradigm shift in modern society. It is important to note that while the benefits of AI are numerous, it is equally essential to consider the ethical implications. Furthermore, stakeholders across various sectors must collaborate to ensure responsible deployment.",
        "transp_label": "Likely AI"
    }

##### After appeal

Response

    {
        "appeal_created": "2026-06-28T21:48:29.713338+00:00",
        "appeal_id": "6816516a-c07b-404d-8834-2bc1f3894df5",
        "appeal_reason": "This is my writing style, which is formal and hence has less flair. My post was certainly written by me",
        "appeal_status": "Under Review",
        "appeal_updated": "2026-06-28T21:48:29.713338+00:00",
        "audit_id": "39d39e6b-7db2-4032-8337-e6f381d35041",
        "confidence_score": 0.7,
        "created": "2026-06-28T21:48:29.714929+00:00",
        "post_content": "I've been thinking a lot about remote work lately. There are genuine tradeoffs \u2014 flexibility and no commute on one side, isolation and blurred work-life boundaries on the other. Studies show productivity varies widely by individual and role type.",
        "transp_label": "Likely AI"
    },
    {
        "appeal_created": null,
        "appeal_id": null,
        "appeal_reason": null,
        "appeal_status": null,
        "appeal_updated": null,
        "audit_id": "022c656a-c4e8-4db2-83b5-d3ddea59ca8a",
        "confidence_score": 0.2,
        "created": "2026-06-28T21:43:17.914276+00:00",
        "post_content": "ok so i finally tried that new ramen place downtown and honestly? underwhelming. the broth was fine but they put WAY too much sodium in it and i was thirsty for like three hours after. my friend got the spicy version and said it was better. probably won't go back unless someone drags me there",
        "transp_label": "Likely Human"
    },
    {
        "appeal_created": null,
        "appeal_id": null,
        "appeal_reason": null,
        "appeal_status": null,
        "appeal_updated": null,
        "audit_id": "79b97cfc-8ba2-448e-be6b-6aa31a6bffb6",
        "confidence_score": 0.8,
        "created": "2026-06-28T21:42:20.371601+00:00",
        "post_content": "The relationship between monetary policy and asset price inflation has been extensively studied in the literature. Central banks face a fundamental tension between their mandate for price stability and the unintended consequences of prolonged low interest rates on equity and real estate valuations.",
        "transp_label": "Likely AI"
    },
    {
        "appeal_created": "2026-06-28T21:48:29.713338+00:00",
        "appeal_id": "6816516a-c07b-404d-8834-2bc1f3894df5",
        "appeal_reason": "This is my writing style, which is formal and hence has less flair. My post was certainly written by me",
        "appeal_status": "Under Review",
        "appeal_updated": "2026-06-28T21:48:29.713338+00:00",
        "audit_id": "f36f3f72-3471-4c4e-bb51-dbb8beacee21",
        "confidence_score": 0.7,
        "created": "2026-06-28T21:41:20.568438+00:00",
        "post_content": "I've been thinking a lot about remote work lately. There are genuine tradeoffs \u2014 flexibility and no commute on one side, isolation and blurred work-life boundaries on the other. Studies show productivity varies widely by individual and role type.",
        "transp_label": "Likely AI"
    },
    {
        "appeal_created": null,
        "appeal_id": null,
        "appeal_reason": null,
        "appeal_status": null,
        "appeal_updated": null,
        "audit_id": "cc37a493-1576-42a5-8122-1818738d7c66",
        "confidence_score": 0.8,
        "created": "2026-06-28T21:40:39.712169+00:00",
        "post_content": "Artificial intelligence represents a transformative paradigm shift in modern society. It is important to note that while the benefits of AI are numerous, it is equally essential to consider the ethical implications. Furthermore, stakeholders across various sectors must collaborate to ensure responsible deployment.",
        "transp_label": "Likely AI"
    }


### Provenance certificate

A user can apply for a certificate to verify their identity as a human creator. Certified users bypass the detection pipeline entirely and receive a `"Verified"` label on all future posts.

Required fields: `id`, `name`, `dob`, `address`, `ssn`

There are 5 mock users in the database. Verification matches `id`, `name`, `dob`, and `ssn`. If a match is found and no certificate exists, one is created with status `"Active"`.

Certificate data model:
```
certificate_id, creator_id, created, updated, status
```

`POST /prov_certificate`

    User submits identity details → POST /prov_certificate → matches against mock DB → creates certificate record → updates creator as certified → returns success/failure

#### Example Certification request and post with certification     

##### Certification process

Request

    curl -s -X POST http://localhost:8000/prov_certificate \
      -H "Content-Type: application/json" \
      -d '{"id": "U001", "name": "Alice Chen", "dob": "1985-03-12", "ssn": "123-45-6789", "age": 41}' | python3 -m json.tool       

Response

    {
        "certificate_id": "ebad5417-96d7-4973-a238-5ca5d4415a7e",
        "created": "2026-06-28T21:50:05.241068+00:00",
        "creator_id": "U001",
        "status": "Active",
        "success": true
    }


##### Post as a certified creator

Request

    curl -s -X POST http://localhost:8000/post \
      -H "Content-Type: application/json" \
      -d '{
        "creator_id": "U001",
        "content": "Anime these days aren't focusing on the things that leave viewers in awe; they are basically optimizing for good looking characters and art, using old romantic tropes and flashy action sequences."
      }' | python3 -m json.tool

Response

    {
        "post_content": "Anime these days aren't focusing on the things that leave viewers in awe; they are basically optimizing for good looking characters and art, using old romantic tropes and flashy action sequences.",
        "post_id": "e18ec040-32c7-4c04-8df7-5f87a516d7e5",
        "transp_label": "Verified"
    }

### Data model

#### User backend

```
creators: creator_id, creator_name, creator_age, creator_dob, creator_ssn,
           creator_certified, creator_certification_id
```

#### Appeal backend

```
appeals: appeal_id, post_id, appeal_author_id, created, updated, status, appeal_reason
```

#### Content submission

```
posts: post_id, creator_id, certification_id, created, updated,
       llm_score, stylometric_score, statistical_score, confidence_score,
       transp_label, decision_details, content
```

#### Certification process

```
certificates: certificate_id, creator_id, created, updated, status
```

### Audit process

```
audit_logs: audit_id, created, post_id
```
(Joined with posts and appeals at query time for the `/postLog` response.)

### Architecture

```mermaid
flowchart TD
    subgraph Users
        U[User]
        S[Selection]
    end

    subgraph Middle["&nbsp;"]
        direction LR
        subgraph Appeals["Appeals workflow"]
            AP[PUT /appeal]
            GA[GET /appeals]
        end

        subgraph CS["Content submission"]
            subgraph Endpoints["&nbsp;"]
                direction LR
                PS1[POST /post]
                PS2[GET /submission]
            end
            D1[Signal 1: LLM-as-a-judge]
            D2[Signal 2: Stylometric heuristics]
            D3[Signal 3]
            CS1[Confidence scoring]
            CS2[Confidence scoring]
            CS3[Confidence scoring]
            ENS[Ensemble scoring]
            TL[Transparency label]
            RG[Response generation]
        end
    end

    subgraph Audit["Audit"]
        AL[POST /postLog]
    end

    subgraph Database["DB"]
        DB[(SQLite audit log)]
        ADB[(SQLite appeals DB)]
        PDB[(SQLite response DB)]
    end

    subgraph Response["Response"]
        R[Response]
    end

    U --> S
    S --> PS1
    S --> PS2 --> PDB --> R
    S --> AP
    S --> GA
    S --> AL

    PS1 --> D1
    PS1 --> D2
    PS1 --> D3

    D1 --> CS1
    D2 --> CS2
    D3 --> CS3

    CS1 --> ENS
    CS2 --> ENS
    CS3 --> ENS

    ENS --> TL
    TL --> RG
    TL --> AL
    RG --> R
    RG --> PDB

    AL --> DB
    AP --> ADB
    GA --> ADB
```

### AI Tool Plan

#### Detection signals
I used Claude Code to generate `heuristics_guardrail`, `llm_guardrail`, `statistical_guardrail` by providing each section from `planning.md`. 

Over the course of testing with 4 sample posts, I had to modify the files several times for the metrics, ensemble voting and thresholds. I used Claude to help me identify issues during these tests and generic ways to combine my scores. 

Based on my tests I modified thresholds, score combination for each signal and used a mix of majority voting and weighted voting for the final confidence scoring.

#### Appeals, Certification and Flask app workflows
I used Claude Code to generate `appeals.py`, `db.py`, `app.py`, `provenance_certification.py` by providing Data models for Appeals, Certificate, Creator, Posts, Audit and the Architecture diagram from `planning.md`. I additionally had it generate some tests as well. 

During my testing, I had to modify the Data models to allow for joins with other tables in order to reduce the amount of data stored and limit to showing certain data through joins. Since the amount of data is small, this choice worked better for fast responses.(In production, normalized data can make expensive joins when data grows)

I also added error handling for the app as Claude Code did not add this consistently across all API endpoints. I also had it setup audit database writes to be asynchronous so that the main request was not blocked.

### Spec Reflections

1. By setting up the app early to test the first detection signal, this allowed me to test my signal thresholds and validate that the app flow was working. This provided confidence in the overall flow and made it easier to make changes iteratively. This was one of the merits of the specification.

2. Using Test Driven development when testing all detection signals allowed me to calibrate my thresholds, figure out which signals worked and which didn't. This diverged from the specification in terms of having to go back to my planning and significantly redo some of the metrics that was used. This was a lesson to keep the initial signal detection simple so that iterating is easier later on, as calibration required results from testing.

### Limitations

1. Statistical signals uses mean word length and punctuation variety instead of n-gram entropy and compression ratio as originally planned, it makes it less robust on short texts. Better code to handle different types of posts can have it work on all kinds of content.

2. Stylometric and statistical signals can get confused with informal text, leaving classification entirely to the LLM signal in those cases. Length and formality of text matters when making choices on which metrics to use.

3. Mock user database is hardcoded; no real identity verification.
