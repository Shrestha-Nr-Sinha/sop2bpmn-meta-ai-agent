import xml.sax.saxutils as saxutils

def generate_bpmn_xml(process_json):
    """
    BPMN GENERATOR V12.0
    1. ARROWS: Manhattan Routing (Right -> Stub -> Vertical -> Target).
    2. SYSTEMS: Exactly 70px below activity.
    3. GATEWAYS: Uses 'short_label' to prevent clustering.
    4. DOCS: Populated with Description, Risk, and Control.
    """
    
    def clean(text):
        if not text: return ""
        return saxutils.escape(str(text)).replace('"', "&quot;")

    xml_header = '<?xml version="1.0" encoding="UTF-8"?>'
    
    xml = [
        '<bpmn:definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" ',
        'xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" ',
        'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" ',
        'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" ',
        'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" ',
        'id="Definitions_1" targetNamespace="http://bpmn.io/schema/bpmn" exporter="AI_BPMN_Agent">'
    ]

    steps = process_json.get("steps", [])
    org_name = clean(process_json.get("organization_name", "Organization"))
    start_name = clean(process_json.get("start_event_name", "Start"))
    end_name = clean(process_json.get("end_event_name", "End"))

    # --- SETUP ROLES & SYSTEMS ---
    unique_roles = []
    tasks_by_role = {}
    for step in steps:
        role = clean(step.get('lane', 'General'))
        if not role: role = "General"
        if role not in unique_roles:
            unique_roles.append(role)
            tasks_by_role[role] = []
        tasks_by_role[role].append(step['id'])

    it_systems = {} 
    sys_counter = 1
    task_system_map = {} 

    for step in steps:
        s_id = step['id']
        sys_str = step.get('attributes', {}).get('it_system', 'None')
        if sys_str and "none" not in sys_str.lower():
            names = [x.strip() for x in sys_str.split(',')]
            local_refs = []
            for name in names:
                clean_name = clean(name)
                obj_id = f"DataObjectRef_{s_id}_{sys_counter}"
                def_id = f"DataObjectDef_{s_id}_{sys_counter}"
                it_systems[obj_id] = {"name": clean_name, "def": def_id}
                local_refs.append(obj_id)
                sys_counter += 1
            task_system_map[s_id] = local_refs

    # --- LAYOUT CONSTANTS ---
    TASK_W, TASK_H = 100, 80
    GATEWAY_SIZE = 50
    LANE_H = 300  # Height for lane
    START_X, START_Y = 150, 150
    X_GAP = 200   # Horizontal distance between centers
    
    # System Placement logic
    SYSTEM_OFFSET = 70  # Pixel distance below task

    pool_h = len(unique_roles) * LANE_H
    pool_w = (len(steps) * X_GAP) + 400 

    # --- XML STRUCTURE ---
    xml.append(f'  <bpmn:collaboration id="Collaboration_1">')
    xml.append(f'    <bpmn:participant id="Participant_1" name="{org_name}" processRef="Process_1"/>')
    xml.append(f'  </bpmn:collaboration>')
    xml.append(f'  <bpmn:process id="Process_1" isExecutable="false">')
    
    # Lanes
    xml.append('    <bpmn:laneSet id="LaneSet_1">')
    for i, role in enumerate(unique_roles):
        l_id = f"Lane_{i}"
        xml.append(f'      <bpmn:lane id="{l_id}" name="{role}">')
        for t_id in tasks_by_role[role]:
            xml.append(f'        <bpmn:flowNodeRef>{t_id}</bpmn:flowNodeRef>')
            # Gateways are implicitly in the lane of their parent task
            # For strictness we could add them here, but viewers infer it from coords.
        if i == 0:
            xml.append(f'        <bpmn:flowNodeRef>StartEvent_1</bpmn:flowNodeRef>')
            xml.append(f'        <bpmn:flowNodeRef>EndEvent_1</bpmn:flowNodeRef>')
        xml.append(f'      </bpmn:lane>')
    xml.append('    </bpmn:laneSet>')

    # IT Systems
    for obj_id, data in it_systems.items():
        xml.append(f'    <bpmn:dataObjectReference id="{obj_id}" name="{data["name"]}" dataObjectRef="{data["def"]}" />')
        xml.append(f'    <bpmn:dataObject id="{data["def"]}" />')

    # Start Event
    xml.append(f'    <bpmn:startEvent id="StartEvent_1" name="{start_name}"><bpmn:outgoing>Flow_Start</bpmn:outgoing></bpmn:startEvent>')

    # --- NODES GENERATION ---
    last_node_id = "StartEvent_1"
    data_assocs = []
    
    # DI Trackers
    node_coords = {} # {id: (x, y, type)}
    
    curr_cx = START_X + 120
    lane_y_map = {role: START_Y + (i * LANE_H) + (LANE_H/3) for i, role in enumerate(unique_roles)}

    for i, step in enumerate(steps):
        s_id = step['id']
        s_name = clean(step['name'])
        s_type = step.get('type', 'task')
        role = step.get('lane', unique_roles[0])
        if role not in lane_y_map: role = unique_roles[0]
        
        # DOCUMENTATION GENERATION
        desc = clean(step.get('description', s_name))
        risk = clean(step.get('attributes', {}).get('risk', 'None'))
        ctrl = clean(step.get('attributes', {}).get('control', 'None'))
        
        doc_content = (
            f"Activity: {s_name}\n\n"
            f"Description: {desc}\n\n"
            f"--- RISK MANAGEMENT ---\n"
            f"Risk: {risk}\n"
            f"Control: {ctrl}"
        )

        # 1. TASK
        xml.append(f'    <bpmn:task id="{s_id}" name="{s_name}">')
        xml.append(f'      <bpmn:documentation>{doc_content}</bpmn:documentation>')
        xml.append(f'      <bpmn:incoming>Flow_{last_node_id}_to_{s_id}</bpmn:incoming>')
        
        if s_type == 'decision':
            gw_id = f"Gateway_{s_id}"
            xml.append(f'      <bpmn:outgoing>Flow_{s_id}_to_{gw_id}</bpmn:outgoing>')
        else:
             # Just a task, outgoing handled by next loop
             pass
            
        # IT System Links
        if s_id in task_system_map:
            for obj_id in task_system_map[s_id]:
                assoc_id = f"DataAssoc_{obj_id}_to_{s_id}"
                xml.append(f'      <bpmn:dataInputAssociation id="{assoc_id}">')
                xml.append(f'        <bpmn:sourceRef>{obj_id}</bpmn:sourceRef>')
                xml.append(f'        <bpmn:targetRef>{s_id}</bpmn:targetRef>')
                xml.append(f'      </bpmn:dataInputAssociation>')
                data_assocs.append((s_id, obj_id))
        xml.append(f'    </bpmn:task>')
        
        # Store Coords
        cy = lane_y_map[role]
        node_coords[s_id] = (curr_cx, cy, 'task')
        
        # Flow from Prev
        xml.append(f'    <bpmn:sequenceFlow id="Flow_{last_node_id}_to_{s_id}" sourceRef="{last_node_id}" targetRef="{s_id}" />')
        
        last_node_id = s_id
        
        # 2. GATEWAY
        if s_type == 'decision':
            gw_id = f"Gateway_{s_id}"
            # USE SHORT LABEL HERE
            short_lbl = clean(step.get('short_label', 'Approved?'))
            
            curr_cx += 130 # Gap for gateway
            
            xml.append(f'    <bpmn:exclusiveGateway id="{gw_id}" name="{short_lbl}">')
            xml.append(f'      <bpmn:incoming>Flow_{s_id}_to_{gw_id}</bpmn:incoming>')
            xml.append(f'      <bpmn:outgoing>Flow_{gw_id}_Yes</bpmn:outgoing>')
            xml.append(f'    </bpmn:exclusiveGateway>')
            
            xml.append(f'    <bpmn:sequenceFlow id="Flow_{s_id}_to_{gw_id}" sourceRef="{s_id}" targetRef="{gw_id}" />')
            
            node_coords[gw_id] = (curr_cx, cy, 'gateway')
            last_node_id = gw_id

        curr_cx += X_GAP

    # Final End Event
    xml.append(f'    <bpmn:endEvent id="EndEvent_1" name="{end_name}"><bpmn:incoming>Flow_{last_node_id}_to_End</bpmn:incoming></bpmn:endEvent>')
    xml.append(f'    <bpmn:sequenceFlow id="Flow_{last_node_id}_to_End" name="Yes" sourceRef="{last_node_id}" targetRef="EndEvent_1" />')

    xml.append('  </bpmn:process>')

    # --- DI (VISUALS) ---
    xml.append('  <bpmndi:BPMNDiagram id="BPMNDiagram_1"><bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="Collaboration_1">')
    
    # Pool
    xml.append(f'    <bpmndi:BPMNShape id="Shape_Part_1" bpmnElement="Participant_1" isHorizontal="true"><dc:Bounds x="{START_X}" y="{START_Y}" width="{pool_w}" height="{pool_h}" /></bpmndi:BPMNShape>')
    
    cy_tracker = START_Y
    for i, role in enumerate(unique_roles):
        l_id = f"Lane_{i}"
        xml.append(f'    <bpmndi:BPMNShape id="Shape_{l_id}" bpmnElement="{l_id}" isHorizontal="true"><dc:Bounds x="{START_X+30}" y="{cy_tracker}" width="{pool_w-30}" height="{LANE_H}" /></bpmndi:BPMNShape>')
        cy_tracker += LANE_H

    # Start
    start_cy = lane_y_map[unique_roles[0]]
    xml.append(f'    <bpmndi:BPMNShape id="Shape_Start" bpmnElement="StartEvent_1"><dc:Bounds x="{START_X+60}" y="{start_cy-18}" width="36" height="36" /></bpmndi:BPMNShape>')

    # Draw Nodes
    for n_id, (nx, ny, ntype) in node_coords.items():
        if ntype == 'task':
            ty = ny - (TASK_H/2)
            xml.append(f'    <bpmndi:BPMNShape id="Shape_{n_id}" bpmnElement="{n_id}"><dc:Bounds x="{nx}" y="{ty}" width="{TASK_W}" height="{TASK_H}" /></bpmndi:BPMNShape>')
            
            # IT Systems (FIXED 70px)
            if n_id in task_system_map:
                sys_y = ty + TASK_H + SYSTEM_OFFSET # <--- 70px gap
                for obj_id in task_system_map[n_id]:
                    dx = nx + (TASK_W/2) - 18
                    xml.append(f'    <bpmndi:BPMNShape id="Shape_{obj_id}" bpmnElement="{obj_id}"><dc:Bounds x="{dx}" y="{sys_y}" width="36" height="50" /><bpmndi:BPMNLabel><dc:Bounds x="{dx-30}" y="{sys_y+55}" width="100" height="14" /></bpmndi:BPMNLabel></bpmndi:BPMNShape>')
                    xml.append(f'    <bpmndi:BPMNEdge id="Edge_Data_{obj_id}" bpmnElement="DataAssoc_{obj_id}_to_{n_id}"><di:waypoint x="{dx+18}" y="{sys_y}" /><di:waypoint x="{nx+50}" y="{ty+80}" /></bpmndi:BPMNEdge>')
                    sys_y += 80

        elif ntype == 'gateway':
            gy = ny - (GATEWAY_SIZE/2)
            xml.append(f'    <bpmndi:BPMNShape id="Shape_{n_id}" bpmnElement="{n_id}" isMarkerVisible="true"><dc:Bounds x="{nx}" y="{gy}" width="{GATEWAY_SIZE}" height="{GATEWAY_SIZE}" /><bpmndi:BPMNLabel><dc:Bounds x="{nx-25}" y="{gy-25}" width="100" height="14" /></bpmndi:BPMNLabel></bpmndi:BPMNShape>')

    # --- ARROW ROUTING (MANHATTAN) ---
    # Rebuild logic to get src/tgt pairs
    flow_pairs = []
    
    # Start -> First
    first_id = steps[0]['id']
    start_pt = (START_X+96, start_cy) # Start Right Edge
    first_tgt = node_coords[first_id]
    flow_pairs.append( (start_pt, first_tgt, f"Flow_StartEvent_1_to_{first_id}") )
    
    prev_id = first_id
    for i in range(len(steps)):
        curr = steps[i]
        cid = curr['id']
        ctype = curr.get('type', 'task')
        
        # Task -> Gateway (same lane, straight line usually)
        if ctype == 'decision':
            gw_id = f"Gateway_{cid}"
            t_coord = node_coords[cid]
            g_coord = node_coords[gw_id]
            
            src_pt = (t_coord[0] + TASK_W, t_coord[1])
            tgt_node = (g_coord[0], g_coord[1], 'gateway') # Target is gateway
            flow_pairs.append( (src_pt, tgt_node, f"Flow_{cid}_to_{gw_id}") )
            
            prev_id = gw_id
        else:
            prev_id = cid
            
        # Connect to NEXT
        if i < len(steps) - 1:
            next_id = steps[i+1]['id']
            
            # Source Coords (Right side)
            src_node = node_coords[prev_id]
            src_w = GATEWAY_SIZE if 'Gateway' in prev_id else TASK_W
            src_pt = (src_node[0] + src_w, src_node[1])
            
            # Target Coords
            tgt_node = node_coords[next_id]
            
            flow_pairs.append( (src_pt, tgt_node, f"Flow_{prev_id}_to_{next_id}") )

    # End Flow
    last_node = node_coords[prev_id]
    src_w = GATEWAY_SIZE if 'Gateway' in prev_id else TASK_W
    src_pt = (last_node[0] + src_w, last_node[1])
    
    end_x = src_pt[0] + 100
    end_y = src_pt[1]
    
    xml.append(f'    <bpmndi:BPMNShape id="Shape_End" bpmnElement="EndEvent_1"><dc:Bounds x="{end_x}" y="{end_y-18}" width="36" height="36" /></bpmndi:BPMNShape>')
    
    # Add final flow to list? No, draw directly to avoid 'type' mismatch
    # Just draw straight line for End
    xml.append(f'    <bpmndi:BPMNEdge id="Edge_Final" bpmnElement="Flow_{prev_id}_to_End"><di:waypoint x="{src_pt[0]}" y="{src_pt[1]}" /><di:waypoint x="{end_x}" y="{end_y}" /></bpmndi:BPMNEdge>')

    # DRAW CALCULATED FLOWS
    for src_pt, tgt_node, fid in flow_pairs:
        # src_pt = (x, y)
        # tgt_node = (x, y, type)
        tx, ty, _ = tgt_node
        sx, sy = src_pt
        
        xml.append(f'    <bpmndi:BPMNEdge id="Edge_{fid}" bpmnElement="{fid}">')
        xml.append(f'      <di:waypoint x="{sx}" y="{sy}" />') # Start
        
        # MANHATTAN LOGIC
        # If Y is different (Lane Change)
        if abs(sy - ty) > 10:
            mid_x = sx + 40 # Stub length
            xml.append(f'      <di:waypoint x="{mid_x}" y="{sy}" />') # Stub Out
            xml.append(f'      <di:waypoint x="{mid_x}" y="{ty}" />') # Vertical Move
            xml.append(f'      <di:waypoint x="{tx}" y="{ty}" />')     # Horizontal to Target
        else:
            # Straight horizontal
            xml.append(f'      <di:waypoint x="{tx}" y="{ty}" />')
            
        xml.append(f'    </bpmndi:BPMNEdge>')

    xml.append('  </bpmndi:BPMNPlane></bpmndi:BPMNDiagram>')
    xml.append('</bpmn:definitions>')
    
    return xml_header + "\n" + "\n".join(xml)