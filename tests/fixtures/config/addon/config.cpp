class CfgPatches { class Addon { requiredAddons[] = {"Base"}; }; };
class CfgVehicles {
    class A { weight = 9; };
    class C: B { slots[] -= {"b"}; displayName = "$STR_C"; };
};
