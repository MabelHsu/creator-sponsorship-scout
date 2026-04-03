# Creator Sponsorship Scout

Built with [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/) and Gemini that helps brands discover the best YouTube creators for sponsorship collaborations. Input your brand type, target market, and desired content direction, and the agent searches YouTube via MCP-connected tools to deliver a Top 3 shortlist with fit analysis and sponsorship angles.

## Live Demo

**Cloud Run URL:** Provided separately in submission form

## Architecture

The system uses an **LLM Agent** connected to a **YouTube MCP Server** via the Model Context Protocol (stdio transport):

```
┌──────────────────────────┐    MCP (stdio)    ┌───────────────────────────┐
│   ADK LlmAgent           │◄─────────────────►│  YouTube MCP Server       │
│   sponsorship_scout      │                   │  (FastMCP)                │
│                          │                   │                           │
│  • Understands brief     │                   │  Tools:                   │
│  • Calls MCP tools       │                   │  • search_youtube_creators│
│  • Analyzes channel data │                   │  • get_channel_details    │
│  • Produces Top 3 list   │                   │  • get_channel_videos     │
└──────────────────────────┘                   └────────────┬──────────────┘
                                                            │
                                                            ▼
                                                   YouTube Data API v3
```

| Component | Role | Details |
| --- | --- | --- |
| **sponsorship_scout** | Root LLM Agent | Interprets brand brief, orchestrates tool calls, produces final shortlist |
| **YouTube MCP Server** | External data source via MCP | FastMCP server exposing 3 tools that wrap YouTube Data API v3 |
| **search_youtube_creators** | MCP Tool | Searches YouTube for channels matching brand criteria |
| **get_channel_details** | MCP Tool | Fetches subscriber count, views, country, topics for a channel |
| **get_channel_videos** | MCP Tool | Gets recent videos with engagement metrics (views, likes, comments) |

### Design Decisions

- **MCP over direct function tools:** Using MCP provides a clean separation between the AI reasoning layer and the data access layer. The YouTube API logic lives in its own server process, making it reusable and independently testable.
- **Stdio transport:** The MCP server runs as a subprocess via stdio, which is the simplest transport for single-agent setups and works seamlessly with `adk web` and Cloud Run.
- **Three specialized tools:** Instead of one monolithic "search and analyze" tool, the agent has three focused tools. This lets Gemini decide which channels deserve deeper investigation, saving API quota.
- **Constrained investigation:** The agent evaluates 5-6 candidates from search results but only fetches detailed videos for the top 3, balancing thoroughness with API quota efficiency.

## Sample Output

**Input:** I'm a fitness supplement brand targeting young adults aged 18-30 in Southeast Asia. I want creators who do workout content and product reviews. Find me the top 3 YouTube creators to sponsor.

**Output:**

```
Here is a Top 3 Shortlist of YouTube creators for your fitness supplement brand:

#1. Varinder Ghuman — 232,000 subscribers
- Channel: https://www.youtube.com/channel/UCHBjDnqvXPx8KcvgNQciRGg
- Stats: 2,594,529 total views, 41 videos, based in India
- Why they're a good fit: Varinder Ghuman is a professional Indian bodybuilder who actively creates content around workout routines and explicit supplement reviews. His channel description mentions "VG Series health & nutrition supplements," indicating a deep understanding and interest in the product category. His content targets a serious fitness audience, which aligns well with a supplement brand, and his regional base in India makes him a strong candidate for reaching the broader Southeast Asian young adult market.
- Sponsorship angles:
  - Dedicated video reviewing your brand's specific supplement products, incorporating them into his workout routine.
  - Integration of your products into his "What I Eat in a Day" or "Pre/Post Workout Routine" style videos.
  - A Q&A session where he discusses the role of supplements in his training and highlights your brand's offerings.
- Recent relevant content:
  - "Best Protein Powders 2025", "My Daily
  - Supplement Routine"

#2. [Channel Name] — [subscribers]
...

#3. [Channel Name] — [subscribers]
...

Summary & Next Steps
All three creators show strong engagement in the fitness and
supplement niche with audiences matching your target demographic.
Recommended approach: Start with a product seeding campaign...
```

## Tech Stack

- **Framework:** [Google ADK](https://google.github.io/adk-docs/)
- **Model:** Gemini 2.5 Flash (via Vertex AI)
- **Protocol:** Model Context Protocol (MCP) with stdio transport
- **MCP Server:** FastMCP (Python)
- **External API:** YouTube Data API v3
- **Deployment:** Google Cloud Run (serverless)
- **Language:** Python

## Project Structure

```
creator-sponsorship-scout/
├── sponsorship_scout/
│   ├── __init__.py      # Package init, exports root_agent
│   └── agent.py         # ADK agent definition with MCP toolset
├── youtube_mcp_server/
│   ├── __init__.py      # Package init
│   └── server.py        # FastMCP server wrapping YouTube Data API
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container config for Cloud Run
├── deploy.sh            # Deployment script
├── .env.example         # Environment variable template
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

## Setup and Deployment

### Prerequisites

- Google Cloud project with billing enabled
- [Cloud Shell](https://shell.cloud.google.com) or local `gcloud` CLI
- YouTube Data API v3 enabled and API key created

### 1. Clone and configure

```bash
git clone https://github.com/MabelHsu/creator-sponsorship-scout.git
cd creator-sponsorship-scout
```

### 2. Enable required APIs

```bash
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  aiplatform.googleapis.com \
  youtube.googleapis.com
```

### 3. Set up environment

```bash
cp .env.example .env
# Edit .env with your values:
# GOOGLE_CLOUD_PROJECT=your-project-id
# GOOGLE_CLOUD_LOCATION=europe-west1
# GOOGLE_GENAI_USE_VERTEXAI=TRUE
# YOUTUBE_API_KEY=your-youtube-api-key
```

### 4. Deploy to Cloud Run

```bash
export YOUTUBE_API_KEY="your-youtube-api-key"

gcloud run deploy creator-sponsorship-scout \
  --project=$(gcloud config get-value project) \
  --source . \
  --region=europe-west1 \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=$(gcloud config get-value project),GOOGLE_CLOUD_LOCATION=europe-west1,GOOGLE_GENAI_USE_VERTEXAI=TRUE,YOUTUBE_API_KEY=$YOUTUBE_API_KEY" \
  --allow-unauthenticated \
  --memory 1Gi \
  --timeout 300
```

### 5. Test

Open the Cloud Run URL in your browser. The ADK UI will load. Select `sponsorship_scout` and try:

- "Find fitness YouTube creators in Singapore"
- "I'm a SaaS productivity tool targeting remote workers. Find creators who do tech reviews and productivity tips."

## Local Development

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
adk web
```

## YouTube API Quota Notes

The YouTube Data API v3 has a default quota of 10,000 units per day. A typical agent interaction uses approximately 300-500 units:

| API Method | Cost | Usage per interaction |
| --- | --- | --- |
| `search.list` | 100 units | 1-2 calls (search + video fetch) |
| `channels.list` | 1 unit | 5-6 calls (channel details) |
| `videos.list` | 1 unit | 3 calls (recent videos) |

This means the demo can handle roughly 20-30 full interactions per day within the free quota.

---

## Lessons Learned and Troubleshooting

Building this project, I ran into several issues that took time to debug. Sharing them here in case they help others.

### 1. FastMCP `description` parameter not supported

**Error:**

```
TypeError: FastMCP.__init__() got an unexpected keyword argument 'description'
```

**What went wrong:** The version of the `mcp` package installed did not support the `description` keyword in `FastMCP()`.

**How I fixed it:** Changed `FastMCP(name="...", description="...")` to the simpler `FastMCP("name-string")` syntax, which works across all versions.

**Takeaway:** MCP is evolving quickly. Check your installed version's API before using keyword arguments from docs or examples.

### 2. 429 RESOURCE_EXHAUSTED — Free tier quota

**Error:**

```
429 RESOURCE_EXHAUSTED: quota exceeded for metric:
generativelanguage.googleapis.com/generate_content_free_tier_requests
```

**What went wrong:** The AI Studio free tier API key has very tight daily limits. A single agent interaction triggers 4-6 Gemini calls internally (thinking → tool call → thinking → tool call → final answer), exhausting the daily quota quickly.

**How I fixed it:** Switched from AI Studio free tier (`GOOGLE_API_KEY`) to Vertex AI (`GOOGLE_GENAI_USE_VERTEXAI=TRUE`). This uses project billing with much higher quotas and is the recommended approach for Cloud Run deployment.

**Takeaway:** For ADK projects, use Vertex AI with project billing. Free tier keys are too restrictive for agents that make multiple model calls per interaction.

### 3. Vertex AI credentials error in Cloud Shell

**Error:**

```
google.auth.exceptions.RefreshError: Unexpected response from metadata server:
service account info is missing 'email' field.
```

**What went wrong:** Cloud Shell's default compute engine credentials didn't include the required email field for Vertex AI authentication.

**How I fixed it:** Ran `gcloud auth application-default login` to set up proper Application Default Credentials, then `gcloud auth application-default set-quota-project PROJECT_ID` to set the billing project.

**Takeaway:** In Cloud Shell, always run `gcloud auth application-default login` before using Vertex AI locally.

### 4. Model not available in region

**Error:**

```
404 NOT_FOUND: Publisher Model .../models/gemini-2.0-flash was not found
```

**What went wrong:** `gemini-2.0-flash` was not available in `us-central1` for my project.

**How I fixed it:** Changed to `gemini-2.5-flash` in `europe-west1`, which matched the available models in my project's Vertex AI Model Garden.

**Takeaway:** Check the [Vertex AI Model Garden](https://console.cloud.google.com/vertex-ai/model-garden) to see which models are available in your project and region before coding.

## Built For

**Gen AI Academy APAC** — Track 2: Connect an AI Agent to One Tool or Data Source using MCP.

## License

This project is for educational purposes as part of the Gen AI Academy APAC program.
