
using System;
using System.IO;
using System.Linq;
using System.Threading;
using CUE4Parse;
using CUE4Parse.FileProvider;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion;
using CUE4Parse_Conversion.Options;

class Program
{
    static void Main(string[] args)
    {
        var paks = @"C:\steam\steamapps\common\Palworld\Pal\Content\Paks";
        var outDir = @"E:\Tools\PakDump\out";
        Directory.CreateDirectory(outDir);

        var provider = new DefaultFileProvider(paks, SearchOption.TopDirectoryOnly, true, new VersionContainer(EGame.GAME_UE5_1));
        provider.MappingsContainer = new CUE4Parse.MappingsProvider.Usmap.FileUsmapTypeMappingsProvider(@"E:\Tools\FModel\cfg\Mappings.usmap");
        provider.Initialize();
        provider.Mount();
        Console.WriteLine("mounted files=" + provider.Files.Count);

        var paths = args.Length > 0 ? args : new[] { "Pal/Content/Pal/Model/Character/Player/Body/Female/SK_Player_Female" };
        var options = new ExportOptions
        {
            MeshFormat = EMeshFormat.Gltf2,
            ExportMaterials = false,
            ExportMorphTargets = false,
            SocketFormat = ESocketFormat.None,
        };

        foreach (var p in paths)
        {
            try
            {
                var obj = provider.LoadPackageObject(p);
                Console.WriteLine("loaded " + p + " -> " + obj.GetType().Name);
                var session = new ExportSession(options);
                session.Add(obj);
                var res = session.RunAsync(outDir, options, null, CancellationToken.None).GetAwaiter().GetResult();
                foreach (var r in res) Console.WriteLine("RESULT " + r.Success + " " + r.ObjectPath + " :: " + string.Join(" | ", r.DiskFilePaths ?? new System.Collections.Generic.List<string>()) + " " + r.Error?.Message);
            }
            catch (Exception ex) { Console.WriteLine("ERR " + ex); }
        }
        Console.WriteLine("FILES:");
        foreach (var f in Directory.GetFiles(outDir)) Console.WriteLine(" " + f + " " + new FileInfo(f).Length);
    }
}
