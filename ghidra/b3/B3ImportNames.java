// Budokai 3: the port's function map into Ghidra (b3_funcs.csv: Name,Start,End,Size; names carried over from
// Infinite World by tools/port/match_funcs.py): a function at each start, named unless FUN_ / gap_.
//@category PS2
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;
import java.io.*;

public class B3ImportNames extends GhidraScript {
    @Override
    public void run() throws Exception {
        String path = getScriptArgs()[0];
        BufferedReader r = new BufferedReader(new FileReader(path));
        String line = r.readLine();
        int made = 0, named = 0;
        while ((line = r.readLine()) != null) {
            String[] p = line.split(",");
            if (p.length < 3) continue;
            Address a = toAddr(Long.decode(p[1]));
            disassemble(a);
            Function f = getFunctionAt(a);
            if (f == null) {
                f = createFunction(a, null);
                if (f != null) made++;
            }
            if (f != null && !p[0].startsWith("FUN_") && !p[0].startsWith("gap_")) {
                try { f.setName(p[0], SourceType.USER_DEFINED); named++; } catch (Exception e) { }
            }
        }
        r.close();
        println("B3ImportNames: " + made + " functions made, " + named + " named");
    }
}
