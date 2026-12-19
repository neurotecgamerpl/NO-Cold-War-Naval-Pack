using System;
using ColdWarNaval;

internal static class Cg52BalanceTests {
    static void Check(bool state,string note){if(!state)throw new Exception("CG-52 balance: "+note);}
    static PersistentID Id(int i){return new PersistentID{id=i};}
    static Missile NewItem(string key){
        var m=new Missile{persistentID=Id(3),ownerID=Id(1)};
        m.definition.jsonKey=key;
        if(BunkerRules.Tomahawk(key))m.gameObject.AddComponent<TomahawkPlayback>();
        return m;
    }
    static void Register(int i,string key){
        UnitRegistry.entries[Id(i)]=new PersistentUnit{definition=new Definition{jsonKey=key}};
    }
    static float Debit(Missile m,ArmorProperties a,int source,float input,int owner=2){
        PersistentID outer;
        Cg52DamageEvent.Prefix(Id(source),out outer);
        try{
            float p=0,b=input,weight=.75f,f=0;
            if(!Cg52FortPoints.Prefix(m,a,ref p,ref b,ref weight,ref f,0,Id(owner)))return 0;
            if(source==7 || source==0 || owner==1 || owner==3 || owner==0 || input==0 || !BunkerRules.Tomahawk(m.definition.jsonKey)){
                Check(b==input && weight==.75f,"unrelated packet modified");
                return 0;
            }
            return Math.Max(0,b-a.blastArmor)*weight/Math.Max(.1f,a.blastTolerance);
        }finally{Cg52DamageEvent.Finalizer(outer);}
    }
    internal static void Run(){
        Register(4,Catalog.Fort);Register(5,Catalog.Fort);Register(7,Catalog.Standard);
        int trials=0;
        foreach(string variant in new[]{Catalog.TomB,Catalog.TomC}){
            foreach(float factor in new[]{.02f,.1f,.5f,1f,4f,200f}){
                var stock=new ArmorProperties{blastArmor=factor,pierceArmor=2,fireArmor=6,
                    pierceTolerance=2,blastTolerance=factor,fireTolerance=1,overpressureLimit=15};
                var a=Cg52Balance.Profile(stock);
                Check(!ReferenceEquals(a,stock) && stock.blastArmor==factor && a.blastArmor<factor &&
                    a.pierceArmor<2 && a.fireArmor<6 && a.overpressureLimit==15,"clone isolation");
                var m=NewItem(variant);
                float hp=100;
                Cg52PoolHealth.Postfix(m,ref hp);
                Check(hp==40,"on enable");
                foreach(var who in new[]{0,1,3})Debit(m,a,4,50,who);
                Debit(m,a,4,0);Debit(m,a,0,10);Debit(m,a,7,30);
                hp-=Debit(m,a,4,.02f);
                Check(Math.Abs(hp-20)<.01f,"first event");
                Check(Debit(m,a,4,10000)==0,"repeated collider callback");
                hp-=Debit(m,a,5,10000);
                Check(hp<=0 && hp>-.01f,"second event");
                hp=100;
                Cg52PoolHealth.Postfix(m,ref hp);
                Check(hp==40 && Debit(m,a,5,11)>19.99f,"pooled reuse");
                ++trials;
            }
        }
        var other=NewItem(Catalog.Bazalt);
        float untouched=100;
        Cg52PoolHealth.Postfix(other,ref untouched);
        Check(untouched==100,"other definition");
        Debit(other,Cg52Balance.Profile(null),4,56);
        PersistentID old,inner;
        Cg52DamageEvent.Prefix(Id(4),out old);
        Cg52DamageEvent.Prefix(Id(7),out inner);
        Check(!Cg52DamageEvent.current.IsValid,"inner context");
        Cg52DamageEvent.Finalizer(inner);
        Check(Cg52DamageEvent.current==Id(4),"restore context");
        Cg52DamageEvent.Finalizer(old);
        Check(!Cg52DamageEvent.current.IsValid,"reset context");
        UnitRegistry.entries.Clear();
        Console.WriteLine("PASS: RGM-109B/C 40 HP, armor isolation and two different CWSP game events in "+trials+" mock profiles. Duplicate contacts, pooling, other items and nested callbacks passed.");
        Shelter();
    }
    static void Shelter(){
        var ground=NewItem(Catalog.TomC);
        var b=new Building();
        b.definition.code="HGR-H";
        var wall=new UnitPart{parentUnit=b};
        var hp=new UnitPart{parentUnit=b,criticalPart=true};
        b.partLookup.Add(wall);b.partLookup.Add(hp);
        var next=new Building();
        next.definition.code="HGR-H";
        var other=new UnitPart{parentUnit=next,criticalPart=true};
        var link=b.gameObject.AddComponent<Hangar>();
        link.attachedUnit=b;link.criticalPart=hp;
        foreach(var key in new[]{Catalog.TomB,Catalog.Granit,Catalog.Bazalt,Catalog.Harpoon})
            Cg52ShelterContact.Postfix(NewItem(key),wall);
        Cg52ShelterContact.Postfix(ground,null);
        b.IsServer=false;Cg52ShelterContact.Postfix(ground,wall);b.IsServer=true;
        ground.IsServer=false;Cg52ShelterContact.Postfix(ground,wall);ground.IsServer=true;
        b.indestructible=true;Cg52ShelterContact.Postfix(ground,wall);b.indestructible=false;
        foreach(var code in new[]{"HGR-M","REV","HPAD",null}){
            b.definition.code=code;Cg52ShelterContact.Postfix(ground,wall);
        }
        Check(!b.disabled && hp.applied==0 && wall.applied==0,"protected, other types and client");
        b.definition.code="HGR-H";
        Cg52ShelterContact.Postfix(ground,wall);
        Cg52ShelterContact.Postfix(ground,hp);
        Check(b.disabled && hp.applied==1 && hp.hitPoints==0 && hp.credited==ground.ownerID && wall.applied==0,"direct event and credit");
        link.criticalPart=other;
        b.disabled=false;hp.hitPoints=35;
        Cg52ShelterContact.Postfix(ground,wall);
        Check(b.disabled && hp.applied==2 && hp.hitPoints==0 && other.applied==0 && !next.disabled,"same unit only");
        Console.WriteLine("PASS: HGR-H direct contact, attributed HP, child part, partial HP, duplicate, indestructible scenery, HGR-M, REV, HPAD, neighboring unit and MP client exclusions.");
    }
}
