CREATE DATABASE IF NOT EXISTS urban_risk CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE urban_risk;

-- Store manually registered incidents and their reported or model-derived assessment.
CREATE TABLE incidents (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	incident_code VARCHAR(40) NOT NULL, 
	report_time DATETIME NOT NULL, 
	operator_name VARCHAR(120) NOT NULL, 
	description TEXT, 
	latitude FLOAT, 
	longitude FLOAT, 
	state VARCHAR(10), 
	city VARCHAR(120), 
	county VARCHAR(120), 
	status VARCHAR(40) NOT NULL, 
	traffic_disruption_score FLOAT, 
	accessibility_constraint_score FLOAT, 
	road_obstruction BOOL, 
	weather_hazard BOOL, 
	model_inputs JSON, 
	predicted_severity INTEGER, 
	severity_probabilities JSON, 
	cluster_id INTEGER, 
	cluster_profile VARCHAR(120), 
	cluster_distance FLOAT, 
	priority_score FLOAT, 
	priority_level VARCHAR(30), 
	priority_components JSON, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id)
)

;


-- Keep operator-configurable scoring weights and their audit trail.
CREATE TABLE priority_config (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	config_key VARCHAR(80) NOT NULL, 
	config_value JSON NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	UNIQUE (config_key)
)

;


-- Preserve each changed scoring configuration with its actor and prior value.
CREATE TABLE priority_config_history (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	config_key VARCHAR(80) NOT NULL, 
	old_value JSON, 
	new_value JSON NOT NULL, 
	changed_by VARCHAR(120) NOT NULL, 
	changed_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id)
)

;


-- Store an audit event for each relevant operational record change.
CREATE TABLE history (
	id INTEGER NOT NULL AUTO_INCREMENT,
	action VARCHAR(30) NOT NULL,
	entity_type VARCHAR(60) NOT NULL,
	entity_id VARCHAR(80) NOT NULL,
	actor VARCHAR(120) NOT NULL,
	details JSON NOT NULL,
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
	PRIMARY KEY (id)
)

;


-- Define resource recommendation rules and the inventory available to the TMC.
CREATE TABLE recommendation_rules (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(160) NOT NULL, 
	`condition` JSON NOT NULL, 
	resource_category VARCHAR(80) NOT NULL, 
	quantity INTEGER NOT NULL, 
	reason TEXT NOT NULL, 
	enabled BOOL NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_rule_positive CHECK (quantity > 0), 
	UNIQUE (name)
)

;


-- Track DOT resource quantities, coordinates, and operational status.
CREATE TABLE resources (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	resource_code VARCHAR(40) NOT NULL, 
	name VARCHAR(160) NOT NULL, 
	category VARCHAR(80) NOT NULL, 
	description TEXT, 
	total_quantity INTEGER NOT NULL, 
	available_quantity INTEGER NOT NULL, 
	allocated_quantity INTEGER NOT NULL, 
	location VARCHAR(180), 
	latitude FLOAT, 
	longitude FLOAT, 
	operational_status VARCHAR(30) NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_resource_nonnegative CHECK (total_quantity >= 0 AND available_quantity >= 0 AND allocated_quantity >= 0), 
	CONSTRAINT ck_resource_inventory CHECK (available_quantity + allocated_quantity <= total_quantity)
)

;


-- Preserve assessment and status-history records independently of the current incident row.
CREATE TABLE incident_assessments (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	incident_id INTEGER NOT NULL, 
	predicted_severity INTEGER, 
	probabilities JSON, 
	cluster_id INTEGER, 
	cluster_profile VARCHAR(120), 
	cluster_distance FLOAT, 
	priority_score FLOAT, 
	priority_level VARCHAR(30), 
	components JSON, 
	warnings JSON, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(incident_id) REFERENCES incidents (id) ON DELETE CASCADE
)

;


-- Record each incident workflow transition and the operator who made it.
CREATE TABLE incident_status_history (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	incident_id INTEGER NOT NULL, 
	from_status VARCHAR(40), 
	to_status VARCHAR(40) NOT NULL, 
	note TEXT, 
	operator_name VARCHAR(120) NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(incident_id) REFERENCES incidents (id) ON DELETE CASCADE
)

;


-- Track proposed resources separately from human-approved inventory allocations.
CREATE TABLE recommendations (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	incident_id INTEGER NOT NULL, 
	resource_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	reason TEXT NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	operator_note TEXT, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	reviewed_at DATETIME, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_recommendation_positive CHECK (quantity > 0), 
	FOREIGN KEY(incident_id) REFERENCES incidents (id) ON DELETE CASCADE, 
	FOREIGN KEY(resource_id) REFERENCES resources (id)
)

;


-- Track approved assignments, active status, and later resource release.
CREATE TABLE allocations (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	recommendation_id INTEGER NOT NULL, 
	incident_id INTEGER NOT NULL, 
	resource_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	operator_name VARCHAR(120) NOT NULL, 
	allocation_notes TEXT, 
	allocated_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	released_at DATETIME, 
	release_notes TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_allocation_positive CHECK (quantity > 0), 
	UNIQUE (recommendation_id), 
	FOREIGN KEY(recommendation_id) REFERENCES recommendations (id), 
	FOREIGN KEY(incident_id) REFERENCES incidents (id), 
	FOREIGN KEY(resource_id) REFERENCES resources (id)
)

;


-- Record field interventions linked to incidents and, when applicable, allocations.
CREATE TABLE interventions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	incident_id INTEGER NOT NULL, 
	allocation_id INTEGER, 
	intervention_type VARCHAR(80) NOT NULL, 
	notes TEXT NOT NULL, 
	operator_name VARCHAR(120) NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(incident_id) REFERENCES incidents (id) ON DELETE CASCADE, 
	FOREIGN KEY(allocation_id) REFERENCES allocations (id)
)

;

-- Index common lookup and relationship fields used by API filters and joins.
CREATE UNIQUE INDEX ix_incidents_incident_code ON incidents (incident_code);

CREATE INDEX ix_incidents_status ON incidents (status);

CREATE INDEX ix_incident_geo ON incidents (latitude, longitude);

CREATE INDEX ix_priority_config_history_config_key ON priority_config_history (config_key);

CREATE INDEX ix_history_action ON history (action);

CREATE INDEX ix_history_entity_type ON history (entity_type);

CREATE INDEX ix_history_entity_id ON history (entity_id);

CREATE INDEX ix_history_created_at ON history (created_at);

CREATE INDEX ix_resources_category ON resources (category);

CREATE UNIQUE INDEX ix_resources_resource_code ON resources (resource_code);

CREATE INDEX ix_incident_assessments_incident_id ON incident_assessments (incident_id);

CREATE INDEX ix_incident_status_history_incident_id ON incident_status_history (incident_id);

CREATE INDEX ix_recommendations_status ON recommendations (status);

CREATE INDEX ix_recommendations_incident_id ON recommendations (incident_id);

CREATE INDEX ix_recommendations_resource_id ON recommendations (resource_id);

CREATE INDEX ix_allocations_incident_id ON allocations (incident_id);

CREATE INDEX ix_allocations_resource_id ON allocations (resource_id);

CREATE INDEX ix_allocations_status ON allocations (status);

CREATE INDEX ix_interventions_incident_id ON interventions (incident_id);