"""Build the architecture, workflow, use-case, and relational diagrams."""
from graphviz import Digraph
from pathlib import Path
OUT=Path(__file__).parent
def render(name, nodes, edges, rankdir="TB"):
    """Render a labeled node-and-edge diagram as a PNG using Graphviz."""
    g=Digraph(name,format="png")
    g.attr(rankdir=rankdir,bgcolor="white",splines="ortho",nodesep=".35",ranksep=".55",dpi="160")
    g.attr("node",shape="box",style="rounded,filled",fillcolor="#eef5fb",color="#2b5b82",fontname="Arial",fontsize="10",margin=".12,.08")
    g.attr("edge",color="#52748e",arrowsize=".7",fontname="Arial",fontsize="8")
    for key,label,shape in nodes:
        g.node(key,label,shape=shape)
    for a,b,label in edges:
        g.edge(a,b,label=label)
    g.render(filename=str(OUT/name),cleanup=True)
# Draw the system overview and the incident workflow as separate diagrams.
render("architecture",[
("csv","Uploaded historical CSV","cylinder"),("etl","Chunked audit / preprocessing","box"),
("train","Supervised + clustering training","box"),("art","Saved model artifacts","cylinder"),
("ui","HTML / CSS / JavaScript dashboard","box"),("api","FastAPI REST API","box"),
("db","MySQL relational database","cylinder"),("inf","Inference service","box"),
("sev","Severity prediction","box"),("cl","Cluster assignment + OOD check","box"),
("pri","Weighted priority scoring","box"),("rules","Configurable DOT rules","box"),
("human","Authorized human review","ellipse"),("alloc","Transactional allocation / release","box"),
("inv","DOT resource inventory","cylinder"),("audit","Intervention and status history","cylinder")],
[("csv","etl",""),("etl","train",""),("train","art",""),("ui","api","REST"),
("api","db","CRUD / transactions"),("api","inf",""),("art","inf",""),("inf","sev",""),
("inf","cl",""),("sev","pri",""),("cl","pri",""),("api","pri","operator inputs"),
("pri","rules",""),("rules","human","proposal"),("human","alloc","approval"),
("alloc","inv","update stock"),("alloc","audit","audit trail")])
render("data_flow",[
("op","TMC operator","ellipse"),("form","Incident registration","box"),("api","FastAPI validation","box"),
("db","Incident database","cylinder"),("ml","ML assessment","box"),("pred","Severity + cluster outputs","box"),
("priority","Priority score","box"),("rec","DOT resource recommendation","box"),
("human","Human review","ellipse"),("decision","Approve / reject","diamond"),
("alloc","Transactional allocation","box"),("inv","DOT inventory","cylinder"),("track","Intervention tracking","box")],
[("op","form","manual report"),("form","api",""),("api","db","store"),("api","ml","features"),
("ml","pred",""),("pred","priority",""),("db","priority","operator observations"),
("priority","rec",""),("rec","human",""),("human","decision",""),("decision","alloc","approve"),
("alloc","inv","inventory update"),("alloc","track",""),("track","db","history")])
render("use_case",[
("tmc","TMC operator","ellipse"),("sup","DOT supervisor","ellipse"),("mgr","Inventory manager","ellipse"),
("reg","Register incident","ellipse"),("assess","View ML assessment","ellipse"),("review","Review recommendation","ellipse"),
("approve","Approve / reject allocation","ellipse"),("release","Release resources","ellipse"),
("inventory","Manage resource inventory","ellipse"),("rules","Configure rules / weights","ellipse"),
("intervention","Record intervention","ellipse"),("reports","Export reports","ellipse")],
[("tmc","reg",""),("tmc","assess",""),("tmc","intervention",""),("tmc","reports",""),
("sup","review",""),("sup","approve",""),("sup","release",""),("mgr","inventory",""),("mgr","rules","")],"LR")
# Build the relational entity diagram separately because its record nodes need fields.
g=Digraph("er",format="png"); g.attr(rankdir="LR",splines="polyline",nodesep=".35",ranksep=".6",dpi="160")
g.attr("node",shape="record",fontname="Arial",fontsize="8",style="filled",fillcolor="#f4f8fc",color="#315f83")
entities={
"inc":"{INCIDENTS|PK id|UK incident_code|status, report_time|coordinates, operator observations|prediction, cluster, priority}",
"ass":"{INCIDENT_ASSESSMENTS|PK id|FK incident_id|probabilities, components, timestamp}",
"res":"{RESOURCES|PK id|UK resource_code|category, location|total, available, allocated}",
"rec":"{RECOMMENDATIONS|PK id|FK incident_id|FK resource_id|quantity, status, reason}",
"al":"{ALLOCATIONS|PK id|FK recommendation_id|FK incident_id, resource_id|quantity, status, release data}",
"int":"{INTERVENTIONS|PK id|FK incident_id|FK allocation_id|type, notes, operator}",
"hist":"{INCIDENT_STATUS_HISTORY|PK id|FK incident_id|from_status, to_status|operator, timestamp}",
"cfg":"{PRIORITY_CONFIG|PK id|UK config_key|JSON config_value}",
"rule":"{RECOMMENDATION_RULES|PK id|UK name|JSON condition|category, quantity, enabled}",
"p_hist":"{PRIORITY_CONFIG_HISTORY|PK id|config_key|old_value, new_value|changed_by, changed_at}"}
for k,v in entities.items(): g.node(k,v)
for a,b,l in [("inc","ass","1:N"),("inc","rec","1:N"),("res","rec","1:N"),("inc","al","1:N"),("res","al","1:N"),("rec","al","1:0..1"),("inc","int","1:N"),("al","int","1:N"),("inc","hist","1:N"),("cfg","p_hist","1:N config key")]:
    g.edge(a,b,label=l,fontsize="8")
g.render(filename=str(OUT/"er_diagram"),cleanup=True)
print("Rendered architecture, data flow, use-case and ER diagrams.")
