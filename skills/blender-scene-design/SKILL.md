---
name: blender-scene-design
description: Design, troubleshoot, and polish scenes and shots rendered in Blender through the interface or bpy. Use for composition, camera direction, lighting, textures, materials, modeling detail, object contact, and collision checks in stills and animation.
---

# Blender Scene Design

When creating narration for a REVA episode, read [the writing guide](../../studio/SCRIPTING.md) before outlining. Run `python reva.py brief projects/<slug>`, develop the question, evidence and payoff, then draft the narration. Run `python reva.py gate projects/<slug> --stage script` before TTS. The agent handles both steps. Personal review stays outside the pipeline. Skip these steps for silent work and reference analysis.

Work from the intended shot and output format. For an existing scene, inspect the active camera, frame range, render engine, color management, and scene scale before editing. Preserve intentional choices and troubleshoot the requested issue in context.

## Block out the shot

- Set the delivery aspect ratio and frame the main subject before adding detail. For animation, identify the action the audience should read and mark the moments that establish it, reveal it, and show the result.
- Use a neutral clay or solid preview to check proportions, silhouettes, relative sizes, and spacing at the delivery crop. For a targeted revision, use this preview when it helps isolate composition or geometry from shading.
- Give the viewer enough context to understand the action. Check that objects crucial to the shot stay distinguishable from the background and from each other.

## Model for the camera

- Build the large forms, joints, and contact surfaces first. Add geometry where it changes a visible silhouette, opening, edge highlight, or point of contact. Use bump or normal maps for fine relief and consider displacement when the depth must read at a grazing angle.
- Size bevels to the object and material. If edge highlights look uneven, inspect object scale, face orientation, normals, and bevel settings before subdividing. Check applied scale and modifier order with the rig and animation in mind.
- Put fine detail where the camera can resolve it. Use seams, fasteners, wear, and surface variation where construction, handling, or exposure explains them. Review the frame at delivery size to see whether the added detail helps the subject read.

## Light for shape and attention

- Start with one motivated key light, such as a window, a sun, or a practical fixture. Move it to find a shadow direction that describes the form. Adjust apparent source size to control softness. On glossy subjects, check the size and placement of the reflection in camera.
- Add world light, fill, or an edge light where it helps separate the subject or reveals important shadow detail. Check contact shadows and brightness hierarchy at the delivery crop.
- Review exposure and color management with the intended renderer. AgX is a starting point for scenes with a wide brightness range. Test bright materials, shadow detail, and any colors that need to match a reference. [Blender color management](https://docs.blender.org/manual/en/4.5/render/color_management.html)

## Build materials at the right scale

- Use the Principled BSDF response to describe each surface. Set metallic according to the exposed layer, such as bare metal or opaque paint. Tune roughness with a visible highlight and use coat when the surface has a distinct finish. [Principled BSDF](https://docs.blender.org/manual/en/4.5/render/shader_nodes/shader/principled.html)
- Check image color spaces. Use sRGB for base color images authored in sRGB and Non-Color for data maps such as roughness, metallic, height, and normal maps. Route tangent-space normal textures through a Normal Map node. [Blender color management](https://docs.blender.org/manual/en/4.5/render/color_management.html)
- Check UVs with a checker pattern. Review stretching, visible seams, repeated motifs, grain direction, and texel density using the closest planned shot. Set the scale of scratches, grain, and pores relative to the object.
- Check the base material under shot lighting, then add broader variation and subtle micro-detail. Where the finish looks wrong, isolate the roughness, normal strength, and light reflections before adding layers of wear.

## Verify contact and clearance

- For keyframed motion, align pivots and use parenting or constraints where parts should move together. Inspect support points and clearances from the camera and an orthographic view using the evaluated geometry.
- Sample start and end poses, contact transitions, extremes, and frames between keys. Inspect smaller intervals where fast motion passes through tight gaps. Look for unintended penetration, foot sliding, and floating. Account for deliberate compression and overlaps.
- For rigid bodies, use simple collider shapes sized to the contact surfaces. Inspect the effect of collision margins at scene scale and use a concave passive collider where openings matter. If a fast object tunnels, review the collider geometry, scale, and simulation substeps. Validate the sim in motion before baking. [Rigid body collisions](https://docs.blender.org/manual/en/4.5/physics/rigid_body/properties/collisions.html)

## Direct the camera

- Give each shot a clear purpose. Use camera position and angle to establish perspective and relationships, then select focal length for the framing. Match camera speed and direction to the action or reveal.
- Check framing at the important poses and between them. Use F-curves to control starts, stops, and changes of direction. Give the viewer time to register important action. For cuts, check screen direction and eyelines across the edit.
- Keep foreground occlusion intentional. If an object disappears, inspect the camera path, clip range, and blockers. Temporarily disable motion blur and depth of field to diagnose visibility, then verify the intended focus with those effects restored. [Blender cameras](https://docs.blender.org/manual/en/4.5/render/cameras.html)

## Review before the final render

1. Play a fast preview through the affected range at the delivery aspect ratio. Check staging, contact, and camera motion at playback speed, then pause at the risky transitions.
2. Render representative frames with the intended lighting, engine, and color management. Inspect an important action pose, a close-up that reveals material response, and the tightest framing or clearance as applicable.
3. Check the frames at delivery size. If a full render is in scope, confirm that it uses the intended camera, frame range, resolution, and output path.
