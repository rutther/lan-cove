"""Public, versioned links. The active session determines which operations are allowed."""
from . import __version__


def agent_discovery():
    return {
        "format":"lan-cove.discovery/1", "product":"LAN-COVE", "version":__version__,
        "guide":"/llms.txt", "catalog_schema":"/api/v1/openapi.json", "session_info":"/api/v1/info",
        "operations":{"search":"/api/v1/assets","groups":"/api/v1/folders"},
        "authentication":{"access_key_login":"/api/access/login","method":"POST","json_field":"code",
                          "write_header":{"X-Library-Request":"1"},"session":"cookie",
                          "project_bearer_scope":"/api/v2/"},
        "guides":{"modeling":"/library-ui/manual/modeling/SKILL.md",
                  "manual":"/library-ui/manual/agent-tasks.txt",
                  "ingest":"/library-ui/manual/agent-ingest.txt","reference":"/library-ui/manual/ai.html",
                  "optional_client":"/library-ui/manual/agent-client-v1.py"}
    }

