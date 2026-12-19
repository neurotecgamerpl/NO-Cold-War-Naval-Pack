namespace ColdWarNaval {
internal static class NativeStation {
    internal static void Bind(Ship owner,WeaponStation slot,Weapon weapon,Turret turret){
        // Unity serializes WeaponStation inline: only the copy belonging to the
        // live Turret is authoritative. Both UI and the Weapon must use it.
        int index=owner.weaponStations.IndexOf(slot);
        if(index<0){
            slot.Number=(byte)owner.weaponStations.Count;
            owner.RegisterWeaponStation(slot);
        }else{
            slot.Number=(byte)index;
            slot.OwnerUnit=owner;
        }
        slot.WeaponInfo=weapon.info;
        if(slot.Turrets==null || !slot.Turrets.Contains(turret))slot.AssignTurret(turret);
        if(weapon.attachedUnit!=owner)weapon.AttachToUnit(owner);
        weapon.SetWeaponStation(slot);
    }

}
}
