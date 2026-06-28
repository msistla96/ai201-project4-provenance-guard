## Planning Section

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



### Content Submission Endpoint
POST /post - Handles the post guardrail lifecycle and coordination with audit, response generation. Available for non-certified user only.

Happy path:
Non certified user submits post
    User submits post -> Post goes to POST /post -> Detection Signal 1 -> Confidence scoring -> Ensemble scoring ->Transparency Label -> Response 
                                                 -> Detection Signal 2 -> Confidence scoring ->                                        -> POST postLog -> Write to Audit DB log
                                                 -> Detection Signal 3 -> Confidence scoring ->

Each post should capture the data model for Post.


GET /user/posts - Get a list of posts user submited

Happy path:

    Frontend calls GET /user/posts -> Read from SQLLite Post DB --> Response with details of posts for user.
   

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

LLM-as-a-judge will be used to provide a semantic understanding of text to judge if it's a human or AI.

##### Pros:
Syntax, structure and lexicons can fail to capture the tone of humans vs AI i.e AI sounds very polished and to the point due to training and tuning methods.
LLMs are trained on a lot of text and hence are very good with classification tasks.

Example:


##### Cons:
The AI generated text itself can be generated through a process of instructing AI to "sound" more human. In that case, the LLM does not know the source and process of generation.
If the same LLM is used to generate and judge the content, it is more likely to introduce bias in its decisions.


The LLM-as-a-judge will use a prompt to classify the text into the following labels:
1. Likely AI - 0
2. Likely Human - 1
3. Can't tell - 2

##### Implementation

The prompt will also have details about the type of text i.e content created from a creativity process to calibrate its focus on identifying Ai vs human generated content from this perspective alone. 

Along with the labels, it will also include a 1-2 line `decision_details` text explanining briefly why. The final output should be in a JSON format:
{
    label_types: <Add in after response generation>
    source: "LLM"
    decision_details:

}


#### Stylometric heuristics

LLM as a judge is fine for semantics, but it cannot capture details like the structure, syntax and lexicons of text. Stylometric heuristics captures these and because of how the training process changes these metrics for a the model, it overcomes the limitations of LLM-as-a-judge.


##### Pros
Can capture structure of an AI post: Polished, uniform sentence structure. Less variance.


##### Cons
Writing styles vary widely.
These don't capture emotion, tone and semantics of the writer which is important for creative writing.


##### Implementation
The following metrics will be used:
Type-token ratio: Measures unique words
sentence length variance: Measures variance in sentences
punctuation density: Measures punctuation variance
line/Sentence/paragraph burstiness: Measures variance in lines, sentences or paragraphs

Each metric will output a score from 0 to 1. The final metric will be the harmonic mean of all.

Based on which metrics contributed to the final score, a short decision_details should be compiled.

The final output should be in a JSON format:
{
    metric_1_score:
    metric_2_score:
    metric_3_score:
    metric_4_score:
    score:
    source: "stylometric"
    decision_details:

}

#### Information-Theoretic

Information and statistical centric metrics measure data distributions, probabilities and entropy of a given text.

##### Pros
These can catch data distibution patterns generated by AI as AI uses probability distributions to decide which word to generate in a sequence.


##### Cons
Since they focus on the text from a mathematical perspective, they do not capture complex information about tone, style, structure and semantics.


##### Implementation

The following metrics will be used:

n-gram entropy:
compression ratio: 

Each metric will output a score from 0 to 1. The final metric will be the inverse product of the two metrics.



Based on which metrics contributed to the final score, a short decision_details should be compiled.

The final output should be in a JSON format:
{
    metric_1_score:
    metric_2_score:
    score:
    source: "statistical"
    decision_details:

}

### Confidence Scoring with Uncertainty

The final scoring from each signal will use a majority voting which selects one from 3 labels:
1. 0.66 - 1: Likely AI
2. 0 - 0.33: Likely Human
3. 0.33 - 0.66: Uncertain

Since there are only 3 signals here, we will not be worried about a tie breaking scenario.

#### Positive and Negative

Positive is the post classified as Likely AI and true label is AI.
Negative is the post classified as Likely Human and true label is Human.

False positive is the post classified as Likely AI and true label is Human.
False negative is the post classified as Likely Human and true label is AI.

For a creative writing platform, a False positive are more harmful to the community than a False negative as False positives destroy trust in the tool and can lead high appeal rates, which defeats the purpose of the tool. A False negative cannot be detected that easily by users and hence will not affect the commnunity directly.
It's important to make sure that the False negatives are monitored to make sure that the decisions are because the labels are indistinguishable and not due to poor classification decisions.

#### Rates of acceptable false positives
Less than 1% of requests

#### Rates of acceptable false negatives
Less than 2% of requests

#### Edge cases

1. Some metrics above work for more formal, larger pieces of text. Shorter text may have discrepancies.
2. All three signals disagree with each other and it becomes difficult to decide if being Uncertain is better or have some signal be more certain than others.

### Transparency Label 

#### Response Generation

An LLM will be used to craft the final response to the user about the post.
The Prompt will include the following details:

1. The label from the previous step will be used, along with any decision details.
2. Use the decision details given to explain what contributed to the labelling decision from the final confidence score. This should be non technical and user friendly.
3. Add a suggestion at the end to appeal the decision if they think it is not right and add the link to the Appeals tab.

Post
post_id:
user_id:
certification_id:
created:
updated:
llm_score:
stylometric_score:
statistical_score:
ensemble_score:
transp_label:
decision_details:


### Appeals Workflow

This is a separate workflow that is triggered by a user.

## Data Model

appeal_id:
post_id:
appeal_author_id:
created:
updated:
status:
PUT /appeal

User create appeal for their post -> Sends to POST /appeal -> set Appeal status to "Under Review" -> writes Appeal to SQLLite DB-> Returns success/failure response


GET /appeals

User provides user_id -> Sends to GET /appeals -> Gives response of list of appeals and details.


### Rate Limiting

Each content has its own submission patterns: Articles and blog posts may come every week, poems and haikus every day, stories every month/day/week.
AI generated content through bots have a regular pattern of posting: i.e every day or hour. Since their window patterns are tighter than humans,
a rate limiter should be per user, determined by username for simplictiy. Per user request is limited to 5 per hour and 40 per day.

In addition, the server should also not get overloaded and its limits can be tested through load-testing to determine what load can it take. For the scope of this project, we can assume 100 users use the service per day and hence the lower limit is:

Number of users * per user request/day = 100 * 40 = 400 per day.

The upper limit can be 20-30% extra, capping it at 480-500 requests per day.

Use the lower limit.


### Audit Log

The following details should be captured at the same time as the response generation i.e write audit data asynchronously.

post_id:
user_id:
certification_id:
timestamp:
llm_score:
heuristics_score:
ensemble_score:
transp_label:
appealed:
appeal_id:

GET /postLog

User calls GET /postLog -> Response with submission details of the 10 most recent logs.

POST /postLog
Transparency label stage sends final post details-> Sends to POST /postLog -> update SQLLite DB -> Gives response of success/failure

### Provenance certificate

A user has a chance to apply for the certificate. The user must supply the following information:

id:
dob:
address:
ssn:
portfolio: i.e publications, accounts, awards. This can be submitted as a single document.

For the scope of the project, there will be a prefilled database of 5 users with the details and if they match, the certificate is granted. 
Otherwise it's not.
The certficate is stored as the following:

Certificate

certificate_id:
user_id:
created:
updated:
status:


POST /prov_certificate

User requests certification -> Submits details -> Sends to POST /prov_certificate -> verifies details from mock DB -> Creates certification record -> Stores in DB
-> Gives response of success/failure


### Analytics dashboard

Dashboard of three metrics

1. Appeals rate
2. Detection patterns
3. Number of submissions


### Data model

## User backend

Creator

creator_id:
creator_name:
creator_age:
creator_accounts:
creator_certified:
creator_certification_id:


## Appeal backend

Appeal

appeal_id:
post_id:
appeal_author_id:
created:
updated:
status:

## Content submission

Post
post_id:
user_id:
certification_id:
created:
updated:
llm_score:
heuristics_score:
signal3_score:
ensemble_score:
transp_label:
decision_details:


Classifier
source_name:
score:
decision_details:

## Certification process

Certificate

certificate_id:
user_id:
created:
updated:
status:

## Audit process

Audit:

audit_id:
created: 
audit_data:
{
Post data model
}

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
Use Claude Code to generate `heuristics_guardrail`, `llm_guardrail`, `statistical_guardrail` by providing each section from `planning.md`. 

#### Appeals, Certification and Flask app workflows
Use Claude Code to generate `appeals.py`, `db.py`, `app.py`, `provenance_certification.py` by providing Data models for Appeals, Certificate, Creator, Posts, Audit and the Architecture diagram from `planning.md`. 

#### Signal Metrics

Use Claude to decide what metrics work for short text, blog posts, haikus and decide what to include based on the scope.