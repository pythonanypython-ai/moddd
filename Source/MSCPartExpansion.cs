using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using MSCLoader;
using UnityEngine;

public class MSCPartExpansion : Mod
{
    public override string ID { get { return "MSCPartExpansion"; } }
    public override string Name { get { return "MSC Part Expansion"; } }
    public override string Author { get { return "OpenAI"; } }
    public override string Version { get { return "0.3.0"; } }
    public override string Description { get { return "AI-assisted mod: adds eight textured aftermarket components as physical, pickable objects."; } }
    public override Game SupportedGames { get { return Game.MySummerCar; } }

    private const KeyCode SpawnNextKey = KeyCode.F6;
    private const KeyCode SpawnAllKey = KeyCode.F7;

    private readonly List<PartDefinition> _parts = new List<PartDefinition>();
    private readonly Dictionary<string, Material> _materials = new Dictionary<string, Material>();
    private int _nextPart;
    private bool _ready;

    public override void ModSetup()
    {
        SetupFunction(Setup.OnLoad, Mod_OnLoad);
        SetupFunction(Setup.Update, Mod_Update);
    }

    private void Mod_OnLoad()
    {
        _parts.Clear();
        _parts.Add(new PartDefinition("performance_air_filter", "Performance Air Filter", 0.85f, new Vector3(0.40f, 0.45f, 0.40f)));
        _parts.Add(new PartDefinition("alternator_assembly", "Alternator Assembly", 4.20f, new Vector3(0.34f, 0.50f, 0.34f)));
        _parts.Add(new PartDefinition("oil_cooler", "Oil Cooler", 1.80f, new Vector3(0.48f, 0.38f, 0.35f)));
        _parts.Add(new PartDefinition("coilover_suspension", "Coilover Suspension", 3.80f, new Vector3(0.30f, 0.85f, 0.30f)));
        _parts.Add(new PartDefinition("stainless_exhaust_header", "Stainless Exhaust Header", 4.40f, new Vector3(0.45f, 0.90f, 0.30f)));
        _parts.Add(new PartDefinition("performance_radiator", "Performance Radiator", 3.10f, new Vector3(0.58f, 0.55f, 0.27f)));
        _parts.Add(new PartDefinition("performance_battery", "Performance Battery", 10.50f, new Vector3(0.42f, 0.34f, 0.32f)));
        _parts.Add(new PartDefinition("ventilated_brake_assembly", "Ventilated Brake Assembly", 5.60f, new Vector3(0.48f, 0.45f, 0.42f)));

        string root = ModLoader.GetModAssetsFolder(this);
        string partsFolder = Path.Combine(root, "Parts");
        if (!Directory.Exists(partsFolder))
        {
            ModConsole.Print("[MSC Part Expansion] Parts folder missing: " + partsFolder);
            return;
        }

        _ready = true;
        ModConsole.Print("[MSC Part Expansion] Loaded. F6 = spawn next part | F7 = spawn all 8 parts.");
    }

    private void Mod_Update()
    {
        if (!_ready) return;
        if (Input.GetKeyDown(SpawnNextKey))
        {
            PartDefinition def = _parts[_nextPart];
            _nextPart = (_nextPart + 1) % _parts.Count;
            SpawnPart(def, GetGroundSpawnPosition(0, 0));
        }
        if (Input.GetKeyDown(SpawnAllKey))
        {
            int i;
            for (i = 0; i < _parts.Count; i++)
            {
                int col = i % 4;
                int row = i / 4;
                SpawnPart(_parts[i], GetGroundSpawnPosition(col, row));
            }
        }
    }

    private Vector3 GetGroundSpawnPosition(int column, int row)
    {
        Camera cam = Camera.main;
        if (cam == null) return new Vector3(0f, 1.0f, 0f);

        Vector3 forward = cam.transform.forward;
        forward.y = 0f;
        if (forward.sqrMagnitude < 0.001f) forward = Vector3.forward;
        forward.Normalize();

        Vector3 right = cam.transform.right;
        right.y = 0f;
        if (right.sqrMagnitude < 0.001f) right = Vector3.right;
        right.Normalize();

        Vector3 origin = cam.transform.position + forward * 2.0f;
        origin += right * ((column - 1.5f) * 0.95f);
        origin += forward * (row * 1.30f);

        RaycastHit hit;
        Vector3 rayStart = origin + Vector3.up * 2.5f;
        if (Physics.Raycast(rayStart, Vector3.down, out hit, 8.0f))
            return hit.point;

        return origin;
    }

    private void SpawnPart(PartDefinition def, Vector3 position)
    {
        try
        {
            string rootPath = ModLoader.GetModAssetsFolder(this);
            string objPath = Path.Combine(rootPath, "Parts" + Path.DirectorySeparatorChar + def.Id + ".obj");
            if (!File.Exists(objPath))
            {
                ModConsole.Print("[MSC Part Expansion] Missing model: " + objPath);
                return;
            }

            Dictionary<string, ObjGroup> groups = ReadObj(objPath);
            if (groups.Count == 0)
            {
                ModConsole.Print("[MSC Part Expansion] Empty OBJ: " + def.Id);
                return;
            }

            Vector3 min = new Vector3(float.MaxValue, float.MaxValue, float.MaxValue);
            Vector3 max = new Vector3(float.MinValue, float.MinValue, float.MinValue);
            foreach (ObjGroup group in groups.Values)
            {
                int i;
                for (i = 0; i < group.Vertices.Count; i++)
                {
                    Vector3 v = group.Vertices[i];
                    min = Vector3.Min(min, v);
                    max = Vector3.Max(max, v);
                }
            }
            Vector3 center = (min + max) * 0.5f;
            Vector3 size = max - min;
            size += new Vector3(0.035f, 0.035f, 0.035f);

            GameObject root = new GameObject("MSC Extended - " + def.DisplayName);
            root.transform.position = position + Vector3.up * (size.y * 0.5f + 0.08f);
            root.transform.rotation = Quaternion.identity;

            foreach (KeyValuePair<string, ObjGroup> pair in groups)
            {
                ObjGroup group = pair.Value;
                if (group.Vertices.Count < 3 || group.Triangles.Count < 3) continue;

                GameObject child = new GameObject("mesh_" + pair.Key);
                child.transform.parent = root.transform;
                child.transform.localPosition = -center;
                child.transform.localRotation = Quaternion.identity;
                child.transform.localScale = Vector3.one;

                Mesh mesh = new Mesh();
                mesh.name = def.Id + "_" + pair.Key;
                mesh.vertices = group.Vertices.ToArray();
                mesh.uv = group.UVs.ToArray();
                mesh.triangles = group.Triangles.ToArray();
                mesh.RecalculateNormals();
                SmoothDuplicatedNormals(mesh);
                mesh.RecalculateBounds();

                MeshFilter filter = child.AddComponent<MeshFilter>();
                filter.sharedMesh = mesh;
                MeshRenderer renderer = child.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = GetPartMaterial(pair.Key);
            }

            BoxCollider collider = root.AddComponent<BoxCollider>();
            collider.center = Vector3.zero;
            collider.size = size;
            PhysicMaterial physicsMaterial = new PhysicMaterial("MSC_Extended_Part_Physics");
            physicsMaterial.dynamicFriction = 0.78f;
            physicsMaterial.staticFriction = 0.84f;
            physicsMaterial.bounciness = 0.025f;
            collider.material = physicsMaterial;

            Rigidbody body = root.AddComponent<Rigidbody>();
            body.mass = def.Mass;
            body.drag = 0.12f;
            body.angularDrag = 0.18f;
            body.useGravity = true;
            body.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;

            LoadAssets.MakeGameObjectPickable(root);
            ModConsole.Print("[MSC Part Expansion] Spawned: " + def.DisplayName);
        }
        catch (Exception ex)
        {
            ModConsole.Print("[MSC Part Expansion] Failed to spawn " + def.Id + ": " + ex.Message);
        }
    }

    // OBJ export contains duplicated vertices for separate polygon corners.
    // Average normals for coincident positions so curved surfaces shade smoothly.
    private void SmoothDuplicatedNormals(Mesh mesh)
    {
        Vector3[] vertices = mesh.vertices;
        Vector3[] normals = mesh.normals;
        Dictionary<string, Vector3> sums = new Dictionary<string, Vector3>();

        int i;
        for (i = 0; i < vertices.Length; i++)
        {
            string key = PositionKey(vertices[i]);
            Vector3 current;
            if (sums.TryGetValue(key, out current))
                sums[key] = current + normals[i];
            else
                sums.Add(key, normals[i]);
        }

        for (i = 0; i < vertices.Length; i++)
        {
            Vector3 smoothed;
            if (sums.TryGetValue(PositionKey(vertices[i]), out smoothed) && smoothed.sqrMagnitude > 0.000001f)
                normals[i] = smoothed.normalized;
        }

        mesh.normals = normals;
    }

    private string PositionKey(Vector3 value)
    {
        return Mathf.RoundToInt(value.x * 100000f).ToString(CultureInfo.InvariantCulture) + ":" +
               Mathf.RoundToInt(value.y * 100000f).ToString(CultureInfo.InvariantCulture) + ":" +
               Mathf.RoundToInt(value.z * 100000f).ToString(CultureInfo.InvariantCulture);
    }

    private Material GetPartMaterial(string materialName)
    {
        Material cached;
        if (_materials.TryGetValue(materialName, out cached)) return cached;

        Shader shader = Shader.Find("Standard");
        if (shader == null) shader = Shader.Find("Diffuse");
        Material material = new Material(shader);
        material.name = "MSC_EXT_" + materialName;

        string textureFile = "Textures/" + materialName + ".png";
        try
        {
            Texture2D texture = LoadAssets.LoadTexture(this, textureFile, false);
            texture.wrapMode = TextureWrapMode.Repeat;
            texture.filterMode = FilterMode.Bilinear;
            texture.anisoLevel = 8;
            material.mainTexture = texture;
        }
        catch (Exception)
        {
            material.color = GetFallbackColor(materialName);
        }

        try
        {
            Texture2D normal = LoadAssets.LoadTexture(this, "Textures/" + materialName + "_normal.png", true);
            normal.wrapMode = TextureWrapMode.Repeat;
            normal.filterMode = FilterMode.Trilinear;
            normal.anisoLevel = 8;
            if (material.HasProperty("_BumpMap"))
            {
                material.SetTexture("_BumpMap", normal);
                material.EnableKeyword("_NORMALMAP");
                material.SetFloat("_BumpScale", 0.72f);
            }
        }
        catch (Exception) { }

        // Unity Standard shader metallic workflow:
        // MetallicGlossMap.RGB = metallic, MetallicGlossMap.A = smoothness.
        try
        {
            Texture2D metallicGloss = LoadAssets.LoadTexture(this, "Textures/" + materialName + "_metallicgloss.png", false);
            metallicGloss.wrapMode = TextureWrapMode.Repeat;
            metallicGloss.filterMode = FilterMode.Trilinear;
            metallicGloss.anisoLevel = 8;
            if (material.HasProperty("_MetallicGlossMap"))
            {
                material.SetTexture("_MetallicGlossMap", metallicGloss);
                material.EnableKeyword("_METALLICGLOSSMAP");
                material.SetFloat("_GlossMapScale", 1.0f);
            }
        }
        catch (Exception) { }

        // Height maps are used subtly through the Standard shader parallax feature.
        // The roughness source is already packed into the metallic-gloss map alpha
        // because Unity Standard expects smoothness in that channel.
        try
        {
            Texture2D height = LoadAssets.LoadTexture(this, "Textures/" + materialName + "_height.png", false);
            height.wrapMode = TextureWrapMode.Repeat;
            height.filterMode = FilterMode.Bilinear;
            height.anisoLevel = 8;
            if (material.HasProperty("_ParallaxMap"))
            {
                material.SetTexture("_ParallaxMap", height);
                material.SetFloat("_Parallax", 0.012f);
                material.EnableKeyword("_PARALLAXMAP");
            }
        }
        catch (Exception) { }

        if (material.HasProperty("_Metallic")) material.SetFloat("_Metallic", GetMetallic(materialName));
        if (material.HasProperty("_Glossiness")) material.SetFloat("_Glossiness", GetGlossiness(materialName));
        _materials[materialName] = material;
        return material;
    }

    private float GetMetallic(string name)
    {
        if (name == "aluminum" || name == "steel" || name == "cast_aluminum" || name == "copper" || name == "brass") return 0.92f;
        if (name == "carbon") return 0.34f;
        if (name == "red_coat") return 0.10f;
        return 0.02f;
    }

    private float GetGlossiness(string name)
    {
        if (name == "aluminum" || name == "steel" || name == "brass") return 0.70f;
        if (name == "red_coat") return 0.75f;
        if (name == "black_rubber" || name == "filter_media") return 0.12f;
        if (name == "carbon") return 0.81f;
        return 0.42f;
    }

    private Color GetFallbackColor(string name)
    {
        if (name == "red_coat" || name == "filter_media") return new Color(0.52f, 0.06f, 0.08f);
        if (name == "black_rubber" || name == "black_plastic" || name == "carbon" || name == "dark_slot") return new Color(0.08f, 0.09f, 0.10f);
        if (name == "copper") return new Color(0.65f, 0.32f, 0.16f);
        if (name == "brass") return new Color(0.68f, 0.49f, 0.19f);
        if (name == "label_white") return new Color(0.82f, 0.82f, 0.76f);
        return new Color(0.55f, 0.58f, 0.60f);
    }

    private Dictionary<string, ObjGroup> ReadObj(string path)
    {
        List<Vector3> sourceVertices = new List<Vector3>();
        List<Vector2> sourceUVs = new List<Vector2>();
        Dictionary<string, ObjGroup> groups = new Dictionary<string, ObjGroup>();
        string currentMaterial = "aluminum";
        ObjGroup current;
        groups[currentMaterial] = new ObjGroup();

        string[] lines = File.ReadAllLines(path);
        int lineIndex;
        for (lineIndex = 0; lineIndex < lines.Length; lineIndex++)
        {
            string line = lines[lineIndex].Trim();
            if (line.Length == 0 || line.StartsWith("#")) continue;
            string[] p = line.Split(new char[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            if (p.Length == 0) continue;

            if (p[0] == "v" && p.Length >= 4)
            {
                sourceVertices.Add(new Vector3(ParseFloat(p[1]), ParseFloat(p[2]), ParseFloat(p[3])));
            }
            else if (p[0] == "vt" && p.Length >= 3)
            {
                sourceUVs.Add(new Vector2(ParseFloat(p[1]), ParseFloat(p[2])));
            }
            else if (p[0] == "usemtl" && p.Length >= 2)
            {
                currentMaterial = p[1];
                if (!groups.TryGetValue(currentMaterial, out current))
                {
                    current = new ObjGroup();
                    groups.Add(currentMaterial, current);
                }
            }
            else if (p[0] == "f" && p.Length >= 4)
            {
                if (!groups.TryGetValue(currentMaterial, out current))
                {
                    current = new ObjGroup();
                    groups.Add(currentMaterial, current);
                }
                List<int> faceIndices = new List<int>();
                int t;
                for (t = 1; t < p.Length; t++)
                {
                    string[] indices = p[t].Split('/');
                    int vi = ResolveIndex(indices[0], sourceVertices.Count);
                    int ti = (indices.Length > 1 && indices[1].Length > 0) ? ResolveIndex(indices[1], sourceUVs.Count) : -1;
                    if (vi < 0 || vi >= sourceVertices.Count) continue;
                    current.Vertices.Add(sourceVertices[vi]);
                    current.UVs.Add((ti >= 0 && ti < sourceUVs.Count) ? sourceUVs[ti] : Vector2.zero);
                    faceIndices.Add(current.Vertices.Count - 1);
                }
                for (t = 1; t < faceIndices.Count - 1; t++)
                {
                    current.Triangles.Add(faceIndices[0]);
                    current.Triangles.Add(faceIndices[t]);
                    current.Triangles.Add(faceIndices[t + 1]);
                }
            }
        }
        return groups;
    }

    private int ResolveIndex(string value, int count)
    {
        int index = int.Parse(value, CultureInfo.InvariantCulture);
        if (index < 0) return count + index;
        return index - 1;
    }

    private float ParseFloat(string value)
    {
        return float.Parse(value, CultureInfo.InvariantCulture);
    }

    private class ObjGroup
    {
        public readonly List<Vector3> Vertices = new List<Vector3>();
        public readonly List<Vector2> UVs = new List<Vector2>();
        public readonly List<int> Triangles = new List<int>();
    }

    private class PartDefinition
    {
        public readonly string Id;
        public readonly string DisplayName;
        public readonly float Mass;
        public readonly Vector3 ApproxCollider;

        public PartDefinition(string id, string displayName, float mass, Vector3 collider)
        {
            Id = id;
            DisplayName = displayName;
            Mass = mass;
            ApproxCollider = collider;
        }
    }
}
