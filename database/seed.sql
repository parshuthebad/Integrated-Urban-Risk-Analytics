-- Select the schema created by database/schema.sql.
USE urban_risk;
-- Insert the default scoring weights and priority classification thresholds.
INSERT INTO priority_config (config_key, config_value) VALUES
('weights', JSON_OBJECT('severity',0.30,'traffic_disruption',0.25,'geographical_context',0.15,'historical_profile',0.15,'weather_environment',0.10,'accessibility_constraints',0.05)),
('thresholds', JSON_OBJECT('critical',80,'high',60,'medium',35));

-- Illustrative inventory only. Replace quantities/locations with an authorized DOT inventory.
INSERT INTO resources (resource_code,name,category,description,total_quantity,available_quantity,allocated_quantity,location,operational_status) VALUES
('DOT-PER-001','Traffic management personnel pool','Traffic management personnel','Illustrative seed inventory; replace with real DOT inventory.',12,12,0,'TMC dispatch area','Operational'),
('DOT-INS-001','Road inspection team','Road inspection teams','Illustrative seed inventory.',4,4,0,'District operations depot','Operational'),
('DOT-MNT-001','Road maintenance crew','Road maintenance crews','Illustrative seed inventory.',5,5,0,'District maintenance depot','Operational'),
('DOT-VEH-001','DOT operational vehicle','DOT operational vehicles','Illustrative seed inventory.',8,8,0,'Fleet yard','Operational'),
('DOT-CLR-001','Road clearance equipment set','Road clearance and maintenance equipment','Illustrative seed inventory.',3,3,0,'Equipment yard','Operational'),
('DOT-TTC-001','Temporary traffic control kit','Temporary traffic control equipment','Illustrative seed inventory.',10,10,0,'Traffic operations store','Operational'),
('DOT-DIV-001','Diversion signage set','Traffic diversion equipment and signage','Illustrative seed inventory.',6,6,0,'Traffic operations store','Operational');

INSERT INTO recommendation_rules (name,condition,resource_category,quantity,reason,enabled) VALUES
('High-impact obstruction support',JSON_OBJECT('min_severity',3,'road_obstruction',true),'Road maintenance crews',1,'Predicted traffic-impact severity is high and operator reports an obstruction.',true),
('High disruption traffic control',JSON_OBJECT('min_disruption',60),'Traffic management personnel',2,'Operator-reported disruption is high; traffic management support may be useful.',true),
('Diversion signage for major disruption',JSON_OBJECT('min_disruption',70),'Traffic diversion equipment and signage',2,'High operator-reported disruption may require a diversion plan.',true),
('Weather-related inspection',JSON_OBJECT('weather_hazard',true),'Road inspection teams',1,'Operator reports a weather/environmental hazard requiring inspection.',true);
