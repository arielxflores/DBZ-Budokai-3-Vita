// Budokai 3: every function's decompiled C, one file per 64 functions by address (decomp/NNNN.c), and
// functions.csv (name, start, end, size, calls). Args: <out dir> [seconds per function, default 20]
//@category PS2
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import java.io.*;
import java.util.*;

public class B3ExportDecomp extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        File out = new File(args[0]);
        int secs = args.length > 1 ? Integer.parseInt(args[1]) : 20;
        new File(out, "decomp").mkdirs();
        DecompInterface d = new DecompInterface();
        DecompileOptions o = new DecompileOptions();
        d.setOptions(o);
        d.toggleCCode(true);
        d.toggleSyntaxTree(false);
        d.setSimplificationStyle("decompile");
        d.openProgram(currentProgram);
        PrintWriter csv = new PrintWriter(new FileWriter(new File(out, "functions.csv")));
        csv.println("Name,Start,End,Size");
        List<Function> fs = new ArrayList<>();
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) fs.add(f);
        int n = 0, failed = 0;
        PrintWriter w = null;
        for (Function f : fs) {
            if (monitor.isCancelled()) break;
            long s = f.getEntryPoint().getOffset(), e = f.getBody().getMaxAddress().getOffset() + 1;
            csv.printf("%s,0x%08x,0x%08x,%d%n", f.getName(), s, e, e - s);
            if (n % 64 == 0) {
                if (w != null) w.close();
                w = new PrintWriter(new FileWriter(new File(out, String.format("decomp/%04d.c", n / 64))));
            }
            n++;
            DecompileResults r = d.decompileFunction(f, secs, monitor);
            w.printf("%n// ==== %s @ %08x (%d bytes) ====%n", f.getName(), s, e - s);
            if (r != null && r.decompileCompleted() && r.getDecompiledFunction() != null)
                w.print(r.getDecompiledFunction().getC());
            else { w.println("// (not decompiled: " + (r == null ? "?" : r.getErrorMessage()) + ")"); failed++; }
            if (n % 500 == 0) println("B3ExportDecomp: " + n + " of " + fs.size());
        }
        if (w != null) w.close();
        csv.close();
        d.dispose();
        println("B3ExportDecomp: " + n + " functions, " + failed + " not decompiled");
    }
}
