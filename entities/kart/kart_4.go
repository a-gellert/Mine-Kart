embedded_components {
  id: "mesh"
  type: "mesh"
  data: "material: \"/assets/materials/voxel_palette.material\"\n"
  "vertices: \"/assets/buffers/kart_4.buffer\"\n"
  "textures: \"/assets/textures/palette_256.png\"\n"
  "primitive_type: PRIMITIVE_TRIANGLES\n"
  "position_stream: \"position\"\n"
  "normal_stream: \"normal\"\n"
  ""
}
components {
  id: "wheel_fl"
  component: "/assets/models/wheel.model"
  position { x: -1.05 y: 0.4 z: 1.35 }
}
components {
  id: "wheel_fr"
  component: "/assets/models/wheel.model"
  position { x: 1.05 y: 0.4 z: 1.35 }
}
components {
  id: "wheel_rl"
  component: "/assets/models/wheel.model"
  position { x: -1.05 y: 0.4 z: -1.35 }
}
components {
  id: "wheel_rr"
  component: "/assets/models/wheel.model"
  position { x: 1.05 y: 0.4 z: -1.35 }
}
components {
  id: "shadow"
  component: "/assets/models/shadow_blob.model"
}
components {
  id: "drill"
  component: "/assets/models/drill_cone.model"
  position { x: 0.0 y: 0.75 z: 2.3 }
}
