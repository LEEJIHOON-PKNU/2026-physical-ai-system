<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE eagle SYSTEM "eagle.dtd">
<eagle version="9.6.2">
<drawing>
<settings><setting alwaysvectorfont="no"/><setting verticaltext="up"/></settings>
<grid distance="1" unitdist="mm" unit="mm" style="lines" multiple="1" display="yes" altdistance="0.1" altunitdist="mm" altunit="mm"/>
<layers>
<layer number="1" name="Top" color="4" fill="1" visible="yes" active="yes"/>
<layer number="16" name="Bottom" color="1" fill="1" visible="yes" active="yes"/>
<layer number="17" name="Pads" color="2" fill="1" visible="yes" active="yes"/>
<layer number="18" name="Vias" color="2" fill="1" visible="yes" active="yes"/>
<layer number="19" name="Unrouted" color="6" fill="1" visible="yes" active="yes"/>
<layer number="20" name="Dimension" color="15" fill="1" visible="yes" active="yes"/>
<layer number="21" name="tPlace" color="7" fill="1" visible="yes" active="yes"/>
<layer number="22" name="bPlace" color="7" fill="1" visible="yes" active="yes"/>
<layer number="23" name="tOrigins" color="15" fill="1" visible="yes" active="yes"/>
<layer number="24" name="bOrigins" color="15" fill="1" visible="yes" active="yes"/>
<layer number="25" name="tNames" color="7" fill="1" visible="yes" active="yes"/>
<layer number="26" name="bNames" color="7" fill="1" visible="yes" active="yes"/>
<layer number="27" name="tValues" color="7" fill="1" visible="yes" active="yes"/>
<layer number="28" name="bValues" color="7" fill="1" visible="yes" active="yes"/>
<layer number="29" name="tStop" color="7" fill="3" visible="yes" active="yes"/>
<layer number="30" name="bStop" color="7" fill="6" visible="yes" active="yes"/>
<layer number="31" name="tCream" color="7" fill="4" visible="yes" active="yes"/>
<layer number="32" name="bCream" color="7" fill="5" visible="yes" active="yes"/>
<layer number="39" name="tKeepout" color="4" fill="11" visible="yes" active="yes"/>
<layer number="40" name="bKeepout" color="1" fill="11" visible="yes" active="yes"/>
<layer number="41" name="tRestrict" color="4" fill="10" visible="yes" active="yes"/>
<layer number="42" name="bRestrict" color="1" fill="10" visible="yes" active="yes"/>
<layer number="43" name="vRestrict" color="12" fill="10" visible="yes" active="yes"/>
<layer number="44" name="Drills" color="7" fill="1" visible="yes" active="yes"/>
<layer number="45" name="Holes" color="7" fill="1" visible="yes" active="yes"/>
<layer number="46" name="Milling" color="3" fill="1" visible="yes" active="yes"/>
<layer number="47" name="Measures" color="7" fill="1" visible="yes" active="yes"/>
<layer number="48" name="Document" color="7" fill="1" visible="yes" active="yes"/>
<layer number="49" name="Reference" color="7" fill="1" visible="yes" active="yes"/>
<layer number="51" name="tDocu" color="7" fill="1" visible="yes" active="yes"/>
<layer number="52" name="bDocu" color="7" fill="1" visible="yes" active="yes"/>
<layer number="91" name="Nets" color="2" fill="1" visible="yes" active="yes"/>
<layer number="92" name="Busses" color="1" fill="1" visible="yes" active="yes"/>
<layer number="93" name="Pins" color="2" fill="1" visible="yes" active="yes"/>
<layer number="94" name="Symbols" color="4" fill="1" visible="yes" active="yes"/>
<layer number="95" name="Names" color="7" fill="1" visible="yes" active="yes"/>
<layer number="96" name="Values" color="7" fill="1" visible="yes" active="yes"/>
<layer number="97" name="Info" color="7" fill="1" visible="yes" active="yes"/>
<layer number="98" name="Guide" color="6" fill="1" visible="yes" active="yes"/>
</layers>
<schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">
<libraries><library name="csi_node"><packages><package name="C0603">
<smd name="2" x="0.7" y="0" dx="0.8" dy="0.9" layer="1"/>
<smd name="1" x="-0.7" y="0" dx="0.8" dy="0.9" layer="1"/>
<text x="-1.39" y="1.11" size="1" layer="25">&gt;NAME</text>
<text x="-1.39" y="-2.11" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="C0805">
<smd name="2" x="1" y="0" dx="1.41" dy="1.35" layer="1"/>
<smd name="1" x="-1" y="0" dx="1.41" dy="1.35" layer="1"/>
<text x="-1.964" y="1.304" size="1" layer="25">&gt;NAME</text>
<text x="-1.964" y="-2.304" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="C1206">
<smd name="2" x="1.593" y="0" dx="1.485" dy="1.728" layer="1"/>
<smd name="1" x="-1.593" y="0" dx="1.485" dy="1.728" layer="1"/>
<text x="-2.564" y="1.493" size="1" layer="25">&gt;NAME</text>
<text x="-2.564" y="-2.493" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="ESOP8-TP4056">
<wire x1="2.55" y1="2.05" x2="2.55" y2="-2.05" width="0.15" layer="21"/>
<wire x1="-2.55" y1="0.8" x2="-2.55" y2="2.05" width="0.15" layer="21"/>
<wire x1="-2.55" y1="-0.8" x2="-2.55" y2="-2.05" width="0.15" layer="21"/>
<circle x="-3.03" y="-2.5" radius="0.17" width="0.15" layer="21"/>
<smd name="1" x="-1.905" y="-2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="2" x="-0.635" y="-2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="3" x="0.635" y="-2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="4" x="1.905" y="-2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="5" x="1.905" y="2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="6" x="0.635" y="2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="7" x="-0.635" y="2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="8" x="-1.905" y="2.908" dx="0.6" dy="1.2" layer="1"/>
<smd name="9" x="0" y="0" dx="3.3" dy="2.4" layer="1"/>
<text x="-2.55" y="3.908" size="1" layer="25">&gt;NAME</text>
<text x="-2.55" y="-4.908" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="F1206">
<smd name="1" x="-1.445" y="0" dx="1.19" dy="1.728" layer="1"/>
<smd name="2" x="1.445" y="0" dx="1.19" dy="1.728" layer="1"/>
<text x="-2.269" y="1.493" size="1" layer="25">&gt;NAME</text>
<text x="-2.269" y="-2.493" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="HDR-1X6-254">
<pad name="1" x="-6.35" y="0" drill="1" diameter="1.7" shape="square"/>
<pad name="2" x="-3.81" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="3" x="-1.27" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="4" x="1.27" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="5" x="3.81" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="6" x="6.35" y="0" drill="1" diameter="1.7" shape="round"/>
<text x="-7.9" y="1.7" size="1" layer="25">&gt;NAME</text>
<text x="-7.9" y="-2.7" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="HOLDER-18650-B1BA002">
<wire x1="10.351" y1="38.544" x2="10.351" y2="-38.544" width="0.15" layer="21"/>
<wire x1="-10.351" y1="-38.544" x2="-10.351" y2="38.544" width="0.15" layer="21"/>
<smd name="1" x="0" y="-41.313" dx="7.62" dy="5.08" layer="1"/>
<smd name="2" x="0" y="41.313" dx="7.62" dy="5.08" layer="1"/>
<text x="-3.81" y="44.253" size="1" layer="25">&gt;NAME</text>
<text x="-3.81" y="-45.253" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="IND-SWPA4030">
<smd name="1" x="-1.8" y="0" dx="1.9" dy="3.7" layer="1"/>
<smd name="2" x="1.8" y="0" dx="1.9" dy="3.7" layer="1"/>
<text x="-2.75" y="2.5" size="1" layer="25">&gt;NAME</text>
<text x="-2.75" y="-3.5" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="LD2410C-P">
<wire x1="-11" y1="-13.46" x2="11" y2="-13.46" width="0.15" layer="21"/>
<wire x1="11" y1="-13.46" x2="11" y2="2.54" width="0.15" layer="21"/>
<wire x1="11" y1="2.54" x2="-11" y2="2.54" width="0.15" layer="21"/>
<wire x1="-11" y1="2.54" x2="-11" y2="-13.46" width="0.15" layer="21"/>
<wire x1="-11" y1="-13.46" x2="-9" y2="-11.46" width="0.15" layer="21"/>
<pad name="TX" x="-5.08" y="0" drill="1" diameter="1.8" shape="square"/>
<pad name="RX" x="-2.54" y="0" drill="1" diameter="1.8" shape="round"/>
<pad name="OUT" x="0" y="0" drill="1" diameter="1.8" shape="round"/>
<pad name="GND" x="2.54" y="0" drill="1" diameter="1.8" shape="round"/>
<pad name="VCC" x="5.08" y="0" drill="1" diameter="1.8" shape="round"/>
<text x="-11" y="2.94" size="1" layer="25">&gt;NAME</text>
<text x="-11" y="-14.86" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="LED0805-GREEN">
<wire x1="0.2" y1="0.5" x2="-0.2" y2="0.1" width="0.15" layer="21"/>
<wire x1="-0.2" y1="-0.1" x2="0.2" y2="-0.5" width="0.15" layer="21"/>
<wire x1="0.2" y1="0.5" x2="0.2" y2="-0.5" width="0.15" layer="21"/>
<wire x1="0.443" y1="-1.017" x2="1.993" y2="-1.017" width="0.15" layer="21"/>
<wire x1="1.993" y1="-1.017" x2="1.993" y2="1.015" width="0.15" layer="21"/>
<wire x1="1.993" y1="1.015" x2="0.443" y2="1.015" width="0.15" layer="21"/>
<wire x1="-0.344" y1="-1.043" x2="-1.817" y2="-1.043" width="0.15" layer="21"/>
<wire x1="-2.224" y1="-0.636" x2="-2.224" y2="0.634" width="0.15" layer="21"/>
<wire x1="-1.843" y1="1.015" x2="-0.319" y2="1.015" width="0.15" layer="21"/>
<smd name="2" x="-1.05" y="0" dx="1" dy="1.4" layer="1"/>
<smd name="1" x="1.05" y="0" dx="1" dy="1.4" layer="1"/>
<text x="-2.224" y="1.415" size="1" layer="25">&gt;NAME</text>
<text x="-2.224" y="-2.443" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="LED0805-RED">
<wire x1="0.5" y1="0.95" x2="1.98" y2="0.96" width="0.15" layer="21"/>
<wire x1="0.64" y1="-0.94" x2="1.98" y2="-0.94" width="0.15" layer="21"/>
<wire x1="1.98" y1="0.96" x2="1.98" y2="-0.94" width="0.15" layer="21"/>
<wire x1="-1.75" y1="-0.95" x2="-1.75" y2="-0.95" width="0.15" layer="21"/>
<wire x1="-1.75" y1="0.95" x2="-1.75" y2="0.95" width="0.15" layer="21"/>
<wire x1="-0.5" y1="0.95" x2="-1.75" y2="0.95" width="0.15" layer="21"/>
<wire x1="-0.5" y1="-0.95" x2="-1.75" y2="-0.95" width="0.15" layer="21"/>
<wire x1="-2.1" y1="0.6" x2="-2.1" y2="-0.6" width="0.15" layer="21"/>
<wire x1="0.3" y1="0.5" x2="0.3" y2="-0.5" width="0.15" layer="21"/>
<wire x1="0.3" y1="-0.005" x2="-0.2" y2="-0.005" width="0.15" layer="21"/>
<smd name="2" x="1.1" y="0" dx="1" dy="1.25" layer="1"/>
<smd name="1" x="-1.1" y="0" dx="1" dy="1.25" layer="1"/>
<text x="-2.1" y="1.36" size="1" layer="25">&gt;NAME</text>
<text x="-2.1" y="-2.35" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="R0603">
<smd name="2" x="0.753" y="0" dx="0.806" dy="0.864" layer="1"/>
<smd name="1" x="-0.753" y="0" dx="0.806" dy="0.864" layer="1"/>
<text x="-1.385" y="1.061" size="1" layer="25">&gt;NAME</text>
<text x="-1.385" y="-2.061" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SMA-SS34">
<wire x1="-0.884" y1="1.426" x2="-0.884" y2="-1.426" width="0.15" layer="21"/>
<wire x1="-2.596" y1="1.426" x2="2.596" y2="1.426" width="0.15" layer="21"/>
<wire x1="-2.596" y1="-1.426" x2="2.596" y2="-1.426" width="0.15" layer="21"/>
<smd name="2" x="2.2" y="0" dx="2" dy="2" layer="1"/>
<smd name="1" x="-2.2" y="0" dx="2" dy="2" layer="1"/>
<text x="-3.2" y="1.826" size="1" layer="25">&gt;NAME</text>
<text x="-3.2" y="-2.826" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SOT23-6-MT3608">
<wire x1="1.539" y1="-0.889" x2="1.539" y2="0.889" width="0.15" layer="21"/>
<wire x1="-1.539" y1="-0.889" x2="-1.539" y2="0.889" width="0.15" layer="21"/>
<circle x="-1.668" y="-1.302" radius="0.15" width="0.15" layer="21"/>
<smd name="1" x="-0.95" y="-1.149" dx="0.532" dy="1.072" layer="1"/>
<smd name="2" x="0" y="-1.149" dx="0.532" dy="1.072" layer="1"/>
<smd name="3" x="0.95" y="-1.149" dx="0.532" dy="1.072" layer="1"/>
<smd name="4" x="0.95" y="1.149" dx="0.532" dy="1.072" layer="1"/>
<smd name="5" x="0" y="1.149" dx="0.532" dy="1.072" layer="1"/>
<smd name="6" x="-0.95" y="1.149" dx="0.532" dy="1.072" layer="1"/>
<text x="-1.539" y="2.085" size="1" layer="25">&gt;NAME</text>
<text x="-1.539" y="-3.085" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SOT23-AO3401A">
<wire x1="-0.7" y1="1.5" x2="0.3" y2="1.5" width="0.15" layer="21"/>
<wire x1="-0.7" y1="-1.5" x2="0.3" y2="-1.5" width="0.15" layer="21"/>
<smd name="2" x="1.15" y="0.95" dx="1" dy="0.8" layer="1"/>
<smd name="3" x="-1.15" y="0" dx="1" dy="0.8" layer="1"/>
<smd name="1" x="1.15" y="-0.95" dx="1" dy="0.8" layer="1"/>
<text x="-1.65" y="1.9" size="1" layer="25">&gt;NAME</text>
<text x="-1.65" y="-2.9" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="SW-MSK12C02">
<smd name="4a" x="3.6" y="0.6" dx="1.2" dy="0.7" layer="1"/>
<smd name="4b" x="3.6" y="-1.7" dx="1.2" dy="0.7" layer="1"/>
<smd name="4c" x="-3.6" y="-1.7" dx="1.2" dy="0.7" layer="1"/>
<smd name="4d" x="-3.6" y="0.6" dx="1.2" dy="0.7" layer="1"/>
<smd name="3" x="2.25" y="1.7" dx="0.6" dy="1.524" layer="1"/>
<smd name="2" x="0.75" y="1.7" dx="0.6" dy="1.524" layer="1"/>
<smd name="1" x="-2.25" y="1.7" dx="0.6" dy="1.524" layer="1"/>
<text x="-4.2" y="2.862" size="1" layer="25">&gt;NAME</text>
<text x="-4.2" y="-4.93" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="USBC-16P-2MD073">
<pad name="13a" x="-4.325" y="1.825" drill="1.6" diameter="2" shape="round"/>
<pad name="14a" x="4.325" y="1.825" drill="1.6" diameter="2" shape="round"/>
<pad name="13b" x="-4.325" y="-2.375" drill="1.3" diameter="1.8" shape="round"/>
<pad name="14b" x="4.325" y="-2.375" drill="1.3" diameter="1.8" shape="round"/>
<smd name="A1B12" x="-3.2" y="2.375" dx="0.55" dy="1.1" layer="1"/>
<smd name="A4B9" x="-2.4" y="2.375" dx="0.55" dy="1.1" layer="1"/>
<smd name="B8" x="-1.75" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="A5" x="-1.25" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="B7" x="-0.75" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="A6" x="-0.25" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="A7" x="0.25" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="B6" x="0.75" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="A8" x="1.25" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="B5" x="1.75" y="2.375" dx="0.3" dy="1.1" layer="1"/>
<smd name="B4A9" x="2.4" y="2.375" dx="0.55" dy="1.1" layer="1"/>
<smd name="B1A12" x="3.2" y="2.375" dx="0.55" dy="1.1" layer="1"/>
<text x="-4.925" y="3.325" size="1" layer="25">&gt;NAME</text>
<text x="-4.925" y="-6.375" size="1" layer="27">&gt;VALUE</text>
</package>
<package name="XIAO-THT-2X7">
<wire x1="-8.9" y1="-10.5" x2="8.9" y2="-10.5" width="0.15" layer="21"/>
<wire x1="8.9" y1="-10.5" x2="8.9" y2="10.5" width="0.15" layer="21"/>
<wire x1="8.9" y1="10.5" x2="-8.9" y2="10.5" width="0.15" layer="21"/>
<wire x1="-8.9" y1="10.5" x2="-8.9" y2="-10.5" width="0.15" layer="21"/>
<wire x1="-3.5" y1="10.5" x2="-3.5" y2="12" width="0.15" layer="21"/>
<wire x1="3.5" y1="10.5" x2="3.5" y2="12" width="0.15" layer="21"/>
<wire x1="-3.5" y1="12" x2="3.5" y2="12" width="0.15" layer="21"/>
<wire x1="-2" y1="-10.5" x2="-2" y2="-11.8" width="0.15" layer="21"/>
<wire x1="2" y1="-10.5" x2="2" y2="-11.8" width="0.15" layer="21"/>
<wire x1="-2" y1="-11.8" x2="2" y2="-11.8" width="0.15" layer="21"/>
<pad name="D0" x="-7.625" y="7.62" drill="1" diameter="1.7" shape="square"/>
<pad name="D1" x="-7.625" y="5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D2" x="-7.625" y="2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D3" x="-7.625" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="D4" x="-7.625" y="-2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D5" x="-7.625" y="-5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D6" x="-7.625" y="-7.62" drill="1" diameter="1.7" shape="round"/>
<pad name="5V" x="7.625" y="7.62" drill="1" diameter="1.7" shape="round"/>
<pad name="GND" x="7.625" y="5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="3V3" x="7.625" y="2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D10" x="7.625" y="0" drill="1" diameter="1.7" shape="round"/>
<pad name="D9" x="7.625" y="-2.54" drill="1" diameter="1.7" shape="round"/>
<pad name="D8" x="7.625" y="-5.08" drill="1" diameter="1.7" shape="round"/>
<pad name="D7" x="7.625" y="-7.62" drill="1" diameter="1.7" shape="round"/>
<text x="-8.9" y="12.4" size="1" layer="25">&gt;NAME</text>
<text x="-8.9" y="-13.2" size="1" layer="27">&gt;VALUE</text>
</package></packages><symbols><symbol name="C0603">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="C0805">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="C1206">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="ESOP8-TP4056">
<wire x1="0" y1="-12.7" x2="17.78" y2="-12.7" width="0.254" layer="94"/>
<wire x1="17.78" y1="-12.7" x2="17.78" y2="12.7" width="0.254" layer="94"/>
<wire x1="17.78" y1="12.7" x2="0" y2="12.7" width="0.254" layer="94"/>
<wire x1="0" y1="12.7" x2="0" y2="-12.7" width="0.254" layer="94"/>
<text x="0" y="13.5" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-15.3" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="10.16" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="7.62" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="5.08" visible="pin" length="short" direction="pas"/>
<pin name="4" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="5" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="6" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
<pin name="7" x="-2.54" y="-5.08" visible="pin" length="short" direction="pas"/>
<pin name="8" x="-2.54" y="-7.62" visible="pin" length="short" direction="pas"/>
<pin name="9" x="-2.54" y="-10.16" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="F1206">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="HDR-1X6-254">
<wire x1="0" y1="-8.89" x2="17.78" y2="-8.89" width="0.254" layer="94"/>
<wire x1="17.78" y1="-8.89" x2="17.78" y2="8.89" width="0.254" layer="94"/>
<wire x1="17.78" y1="8.89" x2="0" y2="8.89" width="0.254" layer="94"/>
<wire x1="0" y1="8.89" x2="0" y2="-8.89" width="0.254" layer="94"/>
<text x="0" y="9.69" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-11.49" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="6.35" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="3.81" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="4" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
<pin name="5" x="-2.54" y="-3.81" visible="pin" length="short" direction="pas"/>
<pin name="6" x="-2.54" y="-6.35" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="HOLDER-18650-B1BA002">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="IND-SWPA4030">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="LD2410C-P">
<wire x1="0" y1="-7.62" x2="17.78" y2="-7.62" width="0.254" layer="94"/>
<wire x1="17.78" y1="-7.62" x2="17.78" y2="7.62" width="0.254" layer="94"/>
<wire x1="17.78" y1="7.62" x2="0" y2="7.62" width="0.254" layer="94"/>
<wire x1="0" y1="7.62" x2="0" y2="-7.62" width="0.254" layer="94"/>
<text x="0" y="8.42" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-10.22" size="1.778" layer="96">&gt;VALUE</text>
<pin name="TX" x="-2.54" y="5.08" visible="pin" length="short" direction="pas"/>
<pin name="RX" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="OUT" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="GND" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
<pin name="VCC" x="-2.54" y="-5.08" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="LED0805-GREEN">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="LED0805-RED">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="R0603">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SMA-SS34">
<wire x1="0" y1="-3.81" x2="12.7" y2="-3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="-3.81" x2="12.7" y2="3.81" width="0.254" layer="94"/>
<wire x1="12.7" y1="3.81" x2="0" y2="3.81" width="0.254" layer="94"/>
<wire x1="0" y1="3.81" x2="0" y2="-3.81" width="0.254" layer="94"/>
<text x="0" y="4.61" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-6.41" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SOT23-6-MT3608">
<wire x1="0" y1="-8.89" x2="17.78" y2="-8.89" width="0.254" layer="94"/>
<wire x1="17.78" y1="-8.89" x2="17.78" y2="8.89" width="0.254" layer="94"/>
<wire x1="17.78" y1="8.89" x2="0" y2="8.89" width="0.254" layer="94"/>
<wire x1="0" y1="8.89" x2="0" y2="-8.89" width="0.254" layer="94"/>
<text x="0" y="9.69" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-11.49" size="1.778" layer="96">&gt;VALUE</text>
<pin name="1" x="-2.54" y="6.35" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="3.81" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="4" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
<pin name="5" x="-2.54" y="-3.81" visible="pin" length="short" direction="pas"/>
<pin name="6" x="-2.54" y="-6.35" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SOT23-AO3401A">
<wire x1="0" y1="-5.08" x2="12.7" y2="-5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="-5.08" x2="12.7" y2="5.08" width="0.254" layer="94"/>
<wire x1="12.7" y1="5.08" x2="0" y2="5.08" width="0.254" layer="94"/>
<wire x1="0" y1="5.08" x2="0" y2="-5.08" width="0.254" layer="94"/>
<text x="0" y="5.88" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-7.68" size="1.778" layer="96">&gt;VALUE</text>
<pin name="2" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="SW-MSK12C02">
<wire x1="0" y1="-10.16" x2="17.78" y2="-10.16" width="0.254" layer="94"/>
<wire x1="17.78" y1="-10.16" x2="17.78" y2="10.16" width="0.254" layer="94"/>
<wire x1="17.78" y1="10.16" x2="0" y2="10.16" width="0.254" layer="94"/>
<wire x1="0" y1="10.16" x2="0" y2="-10.16" width="0.254" layer="94"/>
<text x="0" y="10.96" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-12.76" size="1.778" layer="96">&gt;VALUE</text>
<pin name="4a" x="-2.54" y="7.62" visible="pin" length="short" direction="pas"/>
<pin name="4b" x="-2.54" y="5.08" visible="pin" length="short" direction="pas"/>
<pin name="4c" x="-2.54" y="2.54" visible="pin" length="short" direction="pas"/>
<pin name="4d" x="-2.54" y="0" visible="pin" length="short" direction="pas"/>
<pin name="3" x="-2.54" y="-2.54" visible="pin" length="short" direction="pas"/>
<pin name="2" x="-2.54" y="-5.08" visible="pin" length="short" direction="pas"/>
<pin name="1" x="-2.54" y="-7.62" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="USBC-16P-2MD073">
<wire x1="0" y1="-21.59" x2="17.78" y2="-21.59" width="0.254" layer="94"/>
<wire x1="17.78" y1="-21.59" x2="17.78" y2="21.59" width="0.254" layer="94"/>
<wire x1="17.78" y1="21.59" x2="0" y2="21.59" width="0.254" layer="94"/>
<wire x1="0" y1="21.59" x2="0" y2="-21.59" width="0.254" layer="94"/>
<text x="0" y="22.39" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-24.19" size="1.778" layer="96">&gt;VALUE</text>
<pin name="13a" x="-2.54" y="19.05" visible="pin" length="short" direction="pas"/>
<pin name="14a" x="-2.54" y="16.51" visible="pin" length="short" direction="pas"/>
<pin name="13b" x="-2.54" y="13.97" visible="pin" length="short" direction="pas"/>
<pin name="14b" x="-2.54" y="11.43" visible="pin" length="short" direction="pas"/>
<pin name="A1B12" x="-2.54" y="8.89" visible="pin" length="short" direction="pas"/>
<pin name="A4B9" x="-2.54" y="6.35" visible="pin" length="short" direction="pas"/>
<pin name="B8" x="-2.54" y="3.81" visible="pin" length="short" direction="pas"/>
<pin name="A5" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="B7" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
<pin name="A6" x="-2.54" y="-3.81" visible="pin" length="short" direction="pas"/>
<pin name="A7" x="-2.54" y="-6.35" visible="pin" length="short" direction="pas"/>
<pin name="B6" x="-2.54" y="-8.89" visible="pin" length="short" direction="pas"/>
<pin name="A8" x="-2.54" y="-11.43" visible="pin" length="short" direction="pas"/>
<pin name="B5" x="-2.54" y="-13.97" visible="pin" length="short" direction="pas"/>
<pin name="B4A9" x="-2.54" y="-16.51" visible="pin" length="short" direction="pas"/>
<pin name="B1A12" x="-2.54" y="-19.05" visible="pin" length="short" direction="pas"/>
</symbol>
<symbol name="XIAO-THT-2X7">
<wire x1="0" y1="-19.05" x2="17.78" y2="-19.05" width="0.254" layer="94"/>
<wire x1="17.78" y1="-19.05" x2="17.78" y2="19.05" width="0.254" layer="94"/>
<wire x1="17.78" y1="19.05" x2="0" y2="19.05" width="0.254" layer="94"/>
<wire x1="0" y1="19.05" x2="0" y2="-19.05" width="0.254" layer="94"/>
<text x="0" y="19.85" size="1.778" layer="95">&gt;NAME</text>
<text x="0" y="-21.65" size="1.778" layer="96">&gt;VALUE</text>
<pin name="D0" x="-2.54" y="16.51" visible="pin" length="short" direction="pas"/>
<pin name="D1" x="-2.54" y="13.97" visible="pin" length="short" direction="pas"/>
<pin name="D2" x="-2.54" y="11.43" visible="pin" length="short" direction="pas"/>
<pin name="D3" x="-2.54" y="8.89" visible="pin" length="short" direction="pas"/>
<pin name="D4" x="-2.54" y="6.35" visible="pin" length="short" direction="pas"/>
<pin name="D5" x="-2.54" y="3.81" visible="pin" length="short" direction="pas"/>
<pin name="D6" x="-2.54" y="1.27" visible="pin" length="short" direction="pas"/>
<pin name="5V" x="-2.54" y="-1.27" visible="pin" length="short" direction="pas"/>
<pin name="GND" x="-2.54" y="-3.81" visible="pin" length="short" direction="pas"/>
<pin name="3V3" x="-2.54" y="-6.35" visible="pin" length="short" direction="pas"/>
<pin name="D10" x="-2.54" y="-8.89" visible="pin" length="short" direction="pas"/>
<pin name="D9" x="-2.54" y="-11.43" visible="pin" length="short" direction="pas"/>
<pin name="D8" x="-2.54" y="-13.97" visible="pin" length="short" direction="pas"/>
<pin name="D7" x="-2.54" y="-16.51" visible="pin" length="short" direction="pas"/>
</symbol></symbols><devicesets><deviceset name="C0603" prefix="U"><gates><gate name="G$1" symbol="C0603" x="0" y="0"/></gates><devices><device name="" package="C0603"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="C0805" prefix="U"><gates><gate name="G$1" symbol="C0805" x="0" y="0"/></gates><devices><device name="" package="C0805"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="C1206" prefix="U"><gates><gate name="G$1" symbol="C1206" x="0" y="0"/></gates><devices><device name="" package="C1206"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="ESOP8-TP4056" prefix="U"><gates><gate name="G$1" symbol="ESOP8-TP4056" x="0" y="0"/></gates><devices><device name="" package="ESOP8-TP4056"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/>
<connect gate="G$1" pin="4" pad="4"/>
<connect gate="G$1" pin="5" pad="5"/>
<connect gate="G$1" pin="6" pad="6"/>
<connect gate="G$1" pin="7" pad="7"/>
<connect gate="G$1" pin="8" pad="8"/>
<connect gate="G$1" pin="9" pad="9"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="F1206" prefix="U"><gates><gate name="G$1" symbol="F1206" x="0" y="0"/></gates><devices><device name="" package="F1206"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="HDR-1X6-254" prefix="U"><gates><gate name="G$1" symbol="HDR-1X6-254" x="0" y="0"/></gates><devices><device name="" package="HDR-1X6-254"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/>
<connect gate="G$1" pin="4" pad="4"/>
<connect gate="G$1" pin="5" pad="5"/>
<connect gate="G$1" pin="6" pad="6"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="HOLDER-18650-B1BA002" prefix="U"><gates><gate name="G$1" symbol="HOLDER-18650-B1BA002" x="0" y="0"/></gates><devices><device name="" package="HOLDER-18650-B1BA002"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="IND-SWPA4030" prefix="U"><gates><gate name="G$1" symbol="IND-SWPA4030" x="0" y="0"/></gates><devices><device name="" package="IND-SWPA4030"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="LD2410C-P" prefix="U"><gates><gate name="G$1" symbol="LD2410C-P" x="0" y="0"/></gates><devices><device name="" package="LD2410C-P"><connects><connect gate="G$1" pin="TX" pad="TX"/>
<connect gate="G$1" pin="RX" pad="RX"/>
<connect gate="G$1" pin="OUT" pad="OUT"/>
<connect gate="G$1" pin="GND" pad="GND"/>
<connect gate="G$1" pin="VCC" pad="VCC"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="LED0805-GREEN" prefix="U"><gates><gate name="G$1" symbol="LED0805-GREEN" x="0" y="0"/></gates><devices><device name="" package="LED0805-GREEN"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="LED0805-RED" prefix="U"><gates><gate name="G$1" symbol="LED0805-RED" x="0" y="0"/></gates><devices><device name="" package="LED0805-RED"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="R0603" prefix="U"><gates><gate name="G$1" symbol="R0603" x="0" y="0"/></gates><devices><device name="" package="R0603"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SMA-SS34" prefix="U"><gates><gate name="G$1" symbol="SMA-SS34" x="0" y="0"/></gates><devices><device name="" package="SMA-SS34"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SOT23-6-MT3608" prefix="U"><gates><gate name="G$1" symbol="SOT23-6-MT3608" x="0" y="0"/></gates><devices><device name="" package="SOT23-6-MT3608"><connects><connect gate="G$1" pin="1" pad="1"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/>
<connect gate="G$1" pin="4" pad="4"/>
<connect gate="G$1" pin="5" pad="5"/>
<connect gate="G$1" pin="6" pad="6"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SOT23-AO3401A" prefix="U"><gates><gate name="G$1" symbol="SOT23-AO3401A" x="0" y="0"/></gates><devices><device name="" package="SOT23-AO3401A"><connects><connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="3" pad="3"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="SW-MSK12C02" prefix="U"><gates><gate name="G$1" symbol="SW-MSK12C02" x="0" y="0"/></gates><devices><device name="" package="SW-MSK12C02"><connects><connect gate="G$1" pin="4a" pad="4a"/>
<connect gate="G$1" pin="4b" pad="4b"/>
<connect gate="G$1" pin="4c" pad="4c"/>
<connect gate="G$1" pin="4d" pad="4d"/>
<connect gate="G$1" pin="3" pad="3"/>
<connect gate="G$1" pin="2" pad="2"/>
<connect gate="G$1" pin="1" pad="1"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="USBC-16P-2MD073" prefix="U"><gates><gate name="G$1" symbol="USBC-16P-2MD073" x="0" y="0"/></gates><devices><device name="" package="USBC-16P-2MD073"><connects><connect gate="G$1" pin="13a" pad="13a"/>
<connect gate="G$1" pin="14a" pad="14a"/>
<connect gate="G$1" pin="13b" pad="13b"/>
<connect gate="G$1" pin="14b" pad="14b"/>
<connect gate="G$1" pin="A1B12" pad="A1B12"/>
<connect gate="G$1" pin="A4B9" pad="A4B9"/>
<connect gate="G$1" pin="B8" pad="B8"/>
<connect gate="G$1" pin="A5" pad="A5"/>
<connect gate="G$1" pin="B7" pad="B7"/>
<connect gate="G$1" pin="A6" pad="A6"/>
<connect gate="G$1" pin="A7" pad="A7"/>
<connect gate="G$1" pin="B6" pad="B6"/>
<connect gate="G$1" pin="A8" pad="A8"/>
<connect gate="G$1" pin="B5" pad="B5"/>
<connect gate="G$1" pin="B4A9" pad="B4A9"/>
<connect gate="G$1" pin="B1A12" pad="B1A12"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset><deviceset name="XIAO-THT-2X7" prefix="U"><gates><gate name="G$1" symbol="XIAO-THT-2X7" x="0" y="0"/></gates><devices><device name="" package="XIAO-THT-2X7"><connects><connect gate="G$1" pin="D0" pad="D0"/>
<connect gate="G$1" pin="D1" pad="D1"/>
<connect gate="G$1" pin="D2" pad="D2"/>
<connect gate="G$1" pin="D3" pad="D3"/>
<connect gate="G$1" pin="D4" pad="D4"/>
<connect gate="G$1" pin="D5" pad="D5"/>
<connect gate="G$1" pin="D6" pad="D6"/>
<connect gate="G$1" pin="5V" pad="5V"/>
<connect gate="G$1" pin="GND" pad="GND"/>
<connect gate="G$1" pin="3V3" pad="3V3"/>
<connect gate="G$1" pin="D10" pad="D10"/>
<connect gate="G$1" pin="D9" pad="D9"/>
<connect gate="G$1" pin="D8" pad="D8"/>
<connect gate="G$1" pin="D7" pad="D7"/></connects><technologies><technology name=""/></technologies></device></devices></deviceset></devicesets></library></libraries>
<attributes/>
<variantdefs/>
<classes><class number="0" name="default" width="0.2" drill="0.3"/></classes>
<parts>
<part name="U1" library="csi_node" deviceset="XIAO-THT-2X7" device="" value="XIAO ESP32-C6"/>
<part name="J3" library="csi_node" deviceset="LD2410C-P" device="" value="HLK-LD2410C-P"/>
<part name="J7" library="csi_node" deviceset="HDR-1X6-254" device="" value="EXP"/>
<part name="BT1" library="csi_node" deviceset="HOLDER-18650-B1BA002" device="" value="BH-18650-B1BA002"/>
<part name="J4" library="csi_node" deviceset="USBC-16P-2MD073" device="" value="USB-C CHG"/>
<part name="R11" library="csi_node" deviceset="R0603" device="" value="5.1k"/>
<part name="R12" library="csi_node" deviceset="R0603" device="" value="5.1k"/>
<part name="U2" library="csi_node" deviceset="ESOP8-TP4056" device="" value="TP4056"/>
<part name="C2" library="csi_node" deviceset="C0805" device="" value="10uF"/>
<part name="C7" library="csi_node" deviceset="C0805" device="" value="10uF"/>
<part name="R5" library="csi_node" deviceset="R0603" device="" value="2k"/>
<part name="D3" library="csi_node" deviceset="LED0805-RED" device="" value="RED"/>
<part name="R3" library="csi_node" deviceset="R0603" device="" value="1k"/>
<part name="D4" library="csi_node" deviceset="LED0805-GREEN" device="" value="GREEN"/>
<part name="R4" library="csi_node" deviceset="R0603" device="" value="1k"/>
<part name="D1" library="csi_node" deviceset="LED0805-GREEN" device="" value="GREEN"/>
<part name="R1" library="csi_node" deviceset="R0603" device="" value="2.2k"/>
<part name="R9" library="csi_node" deviceset="R0603" device="" value="100k"/>
<part name="R8" library="csi_node" deviceset="R0603" device="" value="100k"/>
<part name="C8" library="csi_node" deviceset="C0603" device="" value="100nF"/>
<part name="C1" library="csi_node" deviceset="C1206" device="" value="22uF"/>
<part name="L1" library="csi_node" deviceset="IND-SWPA4030" device="" value="22uH"/>
<part name="D5" library="csi_node" deviceset="SMA-SS34" device="" value="SS34"/>
<part name="U3" library="csi_node" deviceset="SOT23-6-MT3608" device="" value="MT3608"/>
<part name="C4" library="csi_node" deviceset="C1206" device="" value="22uF"/>
<part name="C5" library="csi_node" deviceset="C1206" device="" value="22uF"/>
<part name="R6" library="csi_node" deviceset="R0603" device="" value="75k"/>
<part name="R7" library="csi_node" deviceset="R0603" device="" value="10k"/>
<part name="D6" library="csi_node" deviceset="SMA-SS34" device="" value="SS34"/>
<part name="D7" library="csi_node" deviceset="SMA-SS34" device="" value="SS34"/>
<part name="SW1" library="csi_node" deviceset="SW-MSK12C02" device="" value="MSK12C02"/>
<part name="Q1" library="csi_node" deviceset="SOT23-AO3401A" device="" value="AO3401A"/>
<part name="R2" library="csi_node" deviceset="R0603" device="" value="100k"/>
<part name="Q2" library="csi_node" deviceset="SOT23-AO3401A" device="" value="AO3401A"/>
<part name="F1" library="csi_node" deviceset="F1206" device="" value="PTC 1.1A"/>
</parts>
<sheets><sheet><plain><text x="10" y="175" size="3.048" layer="97">CSI-NODE-PWR v4.0 - Wi-Fi CSI + 24GHz radar node, JLCPCB PCBA (hand-solder only U1 XIAO and J3 radar)</text><text x="10" y="169" size="1.778" layer="97">Power: BT1+ -&gt; F1 PTC -&gt; Q2 (reverse-battery P-FET) -&gt; VBAT_F -&gt; Q1 load switch (SW1 pulls gate low) -&gt; VSYS</text><text x="10" y="164" size="1.778" layer="97">VSYS -&gt; U3 MT3608 boost 5.1V -&gt; 5V0 -&gt; J3 radar VCC; 5V0 -&gt; D6 -&gt; VUSB (XIAO 5V pin = its VBUS/buck input)</text><text x="10" y="159" size="1.778" layer="97">Charging: J4 USB-C VBUS -&gt; U2 TP4056 (0.6A) -&gt; VBAT_F. D7: XIAO USB 5V -&gt; 5V0 for USB-only bench mode.</text></plain>
<instances>
<instance part="U1" gate="G$1" x="20" y="124.95"/>
<instance part="J3" gate="G$1" x="80" y="136.38"/>
<instance part="J7" gate="G$1" x="140" y="135.11"/>
<instance part="BT1" gate="G$1" x="200" y="140.19"/>
<instance part="J4" gate="G$1" x="200" y="102.79"/>
<instance part="R11" gate="G$1" x="80" y="112.95"/>
<instance part="R12" gate="G$1" x="140" y="110.41"/>
<instance part="U2" gate="G$1" x="80" y="84.44"/>
<instance part="C2" gate="G$1" x="140" y="90.79"/>
<instance part="C7" gate="G$1" x="20" y="90.09"/>
<instance part="R5" gate="G$1" x="140" y="71.17"/>
<instance part="D3" gate="G$1" x="20" y="70.47"/>
<instance part="R3" gate="G$1" x="200" y="65.39"/>
<instance part="D4" gate="G$1" x="80" y="55.93"/>
<instance part="R4" gate="G$1" x="140" y="51.55"/>
<instance part="D1" gate="G$1" x="20" y="50.85"/>
<instance part="R1" gate="G$1" x="200" y="45.77"/>
<instance part="R9" gate="G$1" x="80" y="36.31"/>
<instance part="R8" gate="G$1" x="140" y="31.93"/>
<instance part="C8" gate="G$1" x="20" y="31.23"/>
<instance part="C1" gate="G$1" x="200" y="26.15"/>
<instance part="L1" gate="G$1" x="80" y="16.69"/>
<instance part="D5" gate="G$1" x="140" y="12.31"/>
<instance part="U3" gate="G$1" x="20" y="6.53"/>
<instance part="C4" gate="G$1" x="200" y="6.53"/>
<instance part="C5" gate="G$1" x="80" y="-2.93"/>
<instance part="R6" gate="G$1" x="140" y="-7.31"/>
<instance part="R7" gate="G$1" x="200" y="-13.09"/>
<instance part="D6" gate="G$1" x="20" y="-18.17"/>
<instance part="D7" gate="G$1" x="80" y="-22.55"/>
<instance part="SW1" gate="G$1" x="140" y="-33.28"/>
<instance part="Q1" gate="G$1" x="200" y="-33.98"/>
<instance part="R2" gate="G$1" x="20" y="-37.79"/>
<instance part="Q2" gate="G$1" x="80" y="-43.44"/>
<instance part="F1" gate="G$1" x="200" y="-54.87"/>
</instances>
<busses/>
<nets>
<net name="VBAT+" class="0"><segment><pinref part="BT1" gate="G$1" pin="2"/><wire x1="197.46" y1="138.92" x2="189.84" y2="138.92" width="0.1524" layer="91"/><label x="190.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="F1" gate="G$1" pin="2"/><wire x1="197.46" y1="-56.14" x2="189.84" y2="-56.14" width="0.1524" layer="91"/><label x="190.06" y="-55.54" size="1.27" layer="95"/></segment></net>
<net name="VBAT_PTC" class="0"><segment><pinref part="F1" gate="G$1" pin="1"/><wire x1="197.46" y1="-53.6" x2="189.84" y2="-53.6" width="0.1524" layer="91"/><label x="190.06" y="-53" size="1.27" layer="95"/></segment><segment><pinref part="Q2" gate="G$1" pin="3"/><wire x1="77.46" y1="-43.44" x2="69.84" y2="-43.44" width="0.1524" layer="91"/><label x="70.06" y="-42.84" size="1.27" layer="95"/></segment></net>
<net name="VBAT_F" class="0"><segment><pinref part="Q2" gate="G$1" pin="2"/><wire x1="77.46" y1="-40.9" x2="69.84" y2="-40.9" width="0.1524" layer="91"/><label x="70.06" y="-40.3" size="1.27" layer="95"/></segment><segment><pinref part="Q1" gate="G$1" pin="2"/><wire x1="197.46" y1="-31.44" x2="189.84" y2="-31.44" width="0.1524" layer="91"/><label x="190.06" y="-30.84" size="1.27" layer="95"/></segment><segment><pinref part="R2" gate="G$1" pin="1"/><wire x1="17.46" y1="-39.06" x2="9.84" y2="-39.06" width="0.1524" layer="91"/><label x="10.06" y="-38.46" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="5"/><wire x1="77.46" y1="84.44" x2="69.84" y2="84.44" width="0.1524" layer="91"/><label x="70.06" y="85.04" size="1.27" layer="95"/></segment><segment><pinref part="C7" gate="G$1" pin="1"/><wire x1="17.46" y1="88.82" x2="9.84" y2="88.82" width="0.1524" layer="91"/><label x="10.06" y="89.42" size="1.27" layer="95"/></segment></net>
<net name="GATE" class="0"><segment><pinref part="Q1" gate="G$1" pin="1"/><wire x1="197.46" y1="-36.52" x2="189.84" y2="-36.52" width="0.1524" layer="91"/><label x="190.06" y="-35.92" size="1.27" layer="95"/></segment><segment><pinref part="R2" gate="G$1" pin="2"/><wire x1="17.46" y1="-36.52" x2="9.84" y2="-36.52" width="0.1524" layer="91"/><label x="10.06" y="-35.92" size="1.27" layer="95"/></segment><segment><pinref part="SW1" gate="G$1" pin="2"/><wire x1="137.46" y1="-38.36" x2="129.84" y2="-38.36" width="0.1524" layer="91"/><label x="130.06" y="-37.76" size="1.27" layer="95"/></segment></net>
<net name="VSYS" class="0"><segment><pinref part="Q1" gate="G$1" pin="3"/><wire x1="197.46" y1="-33.98" x2="189.84" y2="-33.98" width="0.1524" layer="91"/><label x="190.06" y="-33.38" size="1.27" layer="95"/></segment><segment><pinref part="U3" gate="G$1" pin="5"/><wire x1="17.46" y1="2.72" x2="9.84" y2="2.72" width="0.1524" layer="91"/><label x="10.06" y="3.32" size="1.27" layer="95"/></segment><segment><pinref part="U3" gate="G$1" pin="4"/><wire x1="17.46" y1="5.26" x2="9.84" y2="5.26" width="0.1524" layer="91"/><label x="10.06" y="5.86" size="1.27" layer="95"/></segment><segment><pinref part="L1" gate="G$1" pin="1"/><wire x1="77.46" y1="17.96" x2="69.84" y2="17.96" width="0.1524" layer="91"/><label x="70.06" y="18.56" size="1.27" layer="95"/></segment><segment><pinref part="C1" gate="G$1" pin="1"/><wire x1="197.46" y1="24.88" x2="189.84" y2="24.88" width="0.1524" layer="91"/><label x="190.06" y="25.48" size="1.27" layer="95"/></segment><segment><pinref part="R8" gate="G$1" pin="1"/><wire x1="137.46" y1="30.66" x2="129.84" y2="30.66" width="0.1524" layer="91"/><label x="130.06" y="31.26" size="1.27" layer="95"/></segment></net>
<net name="SW" class="0"><segment><pinref part="U3" gate="G$1" pin="1"/><wire x1="17.46" y1="12.88" x2="9.84" y2="12.88" width="0.1524" layer="91"/><label x="10.06" y="13.48" size="1.27" layer="95"/></segment><segment><pinref part="L1" gate="G$1" pin="2"/><wire x1="77.46" y1="15.42" x2="69.84" y2="15.42" width="0.1524" layer="91"/><label x="70.06" y="16.02" size="1.27" layer="95"/></segment><segment><pinref part="D5" gate="G$1" pin="2"/><wire x1="137.46" y1="13.58" x2="129.84" y2="13.58" width="0.1524" layer="91"/><label x="130.06" y="14.18" size="1.27" layer="95"/></segment></net>
<net name="5V0" class="0"><segment><pinref part="D5" gate="G$1" pin="1"/><wire x1="137.46" y1="11.04" x2="129.84" y2="11.04" width="0.1524" layer="91"/><label x="130.06" y="11.64" size="1.27" layer="95"/></segment><segment><pinref part="C4" gate="G$1" pin="2"/><wire x1="197.46" y1="7.8" x2="189.84" y2="7.8" width="0.1524" layer="91"/><label x="190.06" y="8.4" size="1.27" layer="95"/></segment><segment><pinref part="C5" gate="G$1" pin="2"/><wire x1="77.46" y1="-1.66" x2="69.84" y2="-1.66" width="0.1524" layer="91"/><label x="70.06" y="-1.06" size="1.27" layer="95"/></segment><segment><pinref part="R6" gate="G$1" pin="2"/><wire x1="137.46" y1="-6.04" x2="129.84" y2="-6.04" width="0.1524" layer="91"/><label x="130.06" y="-5.44" size="1.27" layer="95"/></segment><segment><pinref part="D6" gate="G$1" pin="2"/><wire x1="17.46" y1="-16.9" x2="9.84" y2="-16.9" width="0.1524" layer="91"/><label x="10.06" y="-16.3" size="1.27" layer="95"/></segment><segment><pinref part="D7" gate="G$1" pin="1"/><wire x1="77.46" y1="-23.82" x2="69.84" y2="-23.82" width="0.1524" layer="91"/><label x="70.06" y="-23.22" size="1.27" layer="95"/></segment><segment><pinref part="J3" gate="G$1" pin="VCC"/><wire x1="77.46" y1="131.3" x2="69.84" y2="131.3" width="0.1524" layer="91"/><label x="70.06" y="131.9" size="1.27" layer="95"/></segment></net>
<net name="FB" class="0"><segment><pinref part="U3" gate="G$1" pin="3"/><wire x1="17.46" y1="7.8" x2="9.84" y2="7.8" width="0.1524" layer="91"/><label x="10.06" y="8.4" size="1.27" layer="95"/></segment><segment><pinref part="R6" gate="G$1" pin="1"/><wire x1="137.46" y1="-8.58" x2="129.84" y2="-8.58" width="0.1524" layer="91"/><label x="130.06" y="-7.98" size="1.27" layer="95"/></segment><segment><pinref part="R7" gate="G$1" pin="2"/><wire x1="197.46" y1="-11.82" x2="189.84" y2="-11.82" width="0.1524" layer="91"/><label x="190.06" y="-11.22" size="1.27" layer="95"/></segment></net>
<net name="VUSB" class="0"><segment><pinref part="U1" gate="G$1" pin="5V"/><wire x1="17.46" y1="123.68" x2="9.84" y2="123.68" width="0.1524" layer="91"/><label x="10.06" y="124.28" size="1.27" layer="95"/></segment><segment><pinref part="D6" gate="G$1" pin="1"/><wire x1="17.46" y1="-19.44" x2="9.84" y2="-19.44" width="0.1524" layer="91"/><label x="10.06" y="-18.84" size="1.27" layer="95"/></segment><segment><pinref part="D7" gate="G$1" pin="2"/><wire x1="77.46" y1="-21.28" x2="69.84" y2="-21.28" width="0.1524" layer="91"/><label x="70.06" y="-20.68" size="1.27" layer="95"/></segment><segment><pinref part="R1" gate="G$1" pin="2"/><wire x1="197.46" y1="47.04" x2="189.84" y2="47.04" width="0.1524" layer="91"/><label x="190.06" y="47.64" size="1.27" layer="95"/></segment></net>
<net name="LED_P" class="0"><segment><pinref part="R1" gate="G$1" pin="1"/><wire x1="197.46" y1="44.5" x2="189.84" y2="44.5" width="0.1524" layer="91"/><label x="190.06" y="45.1" size="1.27" layer="95"/></segment><segment><pinref part="D1" gate="G$1" pin="1"/><wire x1="17.46" y1="49.58" x2="9.84" y2="49.58" width="0.1524" layer="91"/><label x="10.06" y="50.18" size="1.27" layer="95"/></segment></net>
<net name="VBUS" class="0"><segment><pinref part="J4" gate="G$1" pin="A4B9"/><wire x1="197.46" y1="109.14" x2="189.84" y2="109.14" width="0.1524" layer="91"/><label x="190.06" y="109.74" size="1.27" layer="95"/></segment><segment><pinref part="J4" gate="G$1" pin="B4A9"/><wire x1="197.46" y1="86.28" x2="189.84" y2="86.28" width="0.1524" layer="91"/><label x="190.06" y="86.88" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="4"/><wire x1="77.46" y1="86.98" x2="69.84" y2="86.98" width="0.1524" layer="91"/><label x="70.06" y="87.58" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="8"/><wire x1="77.46" y1="76.82" x2="69.84" y2="76.82" width="0.1524" layer="91"/><label x="70.06" y="77.42" size="1.27" layer="95"/></segment><segment><pinref part="C2" gate="G$1" pin="1"/><wire x1="137.46" y1="89.52" x2="129.84" y2="89.52" width="0.1524" layer="91"/><label x="130.06" y="90.12" size="1.27" layer="95"/></segment><segment><pinref part="R3" gate="G$1" pin="1"/><wire x1="197.46" y1="64.12" x2="189.84" y2="64.12" width="0.1524" layer="91"/><label x="190.06" y="64.72" size="1.27" layer="95"/></segment><segment><pinref part="R4" gate="G$1" pin="2"/><wire x1="137.46" y1="52.82" x2="129.84" y2="52.82" width="0.1524" layer="91"/><label x="130.06" y="53.42" size="1.27" layer="95"/></segment></net>
<net name="CC1" class="0"><segment><pinref part="J4" gate="G$1" pin="A5"/><wire x1="197.46" y1="104.06" x2="189.84" y2="104.06" width="0.1524" layer="91"/><label x="190.06" y="104.66" size="1.27" layer="95"/></segment><segment><pinref part="R11" gate="G$1" pin="1"/><wire x1="77.46" y1="111.68" x2="69.84" y2="111.68" width="0.1524" layer="91"/><label x="70.06" y="112.28" size="1.27" layer="95"/></segment></net>
<net name="CC2" class="0"><segment><pinref part="J4" gate="G$1" pin="B5"/><wire x1="197.46" y1="88.82" x2="189.84" y2="88.82" width="0.1524" layer="91"/><label x="190.06" y="89.42" size="1.27" layer="95"/></segment><segment><pinref part="R12" gate="G$1" pin="1"/><wire x1="137.46" y1="109.14" x2="129.84" y2="109.14" width="0.1524" layer="91"/><label x="130.06" y="109.74" size="1.27" layer="95"/></segment></net>
<net name="PROG" class="0"><segment><pinref part="U2" gate="G$1" pin="2"/><wire x1="77.46" y1="92.06" x2="69.84" y2="92.06" width="0.1524" layer="91"/><label x="70.06" y="92.66" size="1.27" layer="95"/></segment><segment><pinref part="R5" gate="G$1" pin="1"/><wire x1="137.46" y1="69.9" x2="129.84" y2="69.9" width="0.1524" layer="91"/><label x="130.06" y="70.5" size="1.27" layer="95"/></segment></net>
<net name="CHRG" class="0"><segment><pinref part="U2" gate="G$1" pin="7"/><wire x1="77.46" y1="79.36" x2="69.84" y2="79.36" width="0.1524" layer="91"/><label x="70.06" y="79.96" size="1.27" layer="95"/></segment><segment><pinref part="D3" gate="G$1" pin="1"/><wire x1="17.46" y1="69.2" x2="9.84" y2="69.2" width="0.1524" layer="91"/><label x="10.06" y="69.8" size="1.27" layer="95"/></segment></net>
<net name="LED_C" class="0"><segment><pinref part="R3" gate="G$1" pin="2"/><wire x1="197.46" y1="66.66" x2="189.84" y2="66.66" width="0.1524" layer="91"/><label x="190.06" y="67.26" size="1.27" layer="95"/></segment><segment><pinref part="D3" gate="G$1" pin="2"/><wire x1="17.46" y1="71.74" x2="9.84" y2="71.74" width="0.1524" layer="91"/><label x="10.06" y="72.34" size="1.27" layer="95"/></segment></net>
<net name="STDBY" class="0"><segment><pinref part="U2" gate="G$1" pin="6"/><wire x1="77.46" y1="81.9" x2="69.84" y2="81.9" width="0.1524" layer="91"/><label x="70.06" y="82.5" size="1.27" layer="95"/></segment><segment><pinref part="D4" gate="G$1" pin="2"/><wire x1="77.46" y1="57.2" x2="69.84" y2="57.2" width="0.1524" layer="91"/><label x="70.06" y="57.8" size="1.27" layer="95"/></segment></net>
<net name="LED_S" class="0"><segment><pinref part="R4" gate="G$1" pin="1"/><wire x1="137.46" y1="50.28" x2="129.84" y2="50.28" width="0.1524" layer="91"/><label x="130.06" y="50.88" size="1.27" layer="95"/></segment><segment><pinref part="D4" gate="G$1" pin="1"/><wire x1="77.46" y1="54.66" x2="69.84" y2="54.66" width="0.1524" layer="91"/><label x="70.06" y="55.26" size="1.27" layer="95"/></segment></net>
<net name="SENSE" class="0"><segment><pinref part="R8" gate="G$1" pin="2"/><wire x1="137.46" y1="33.2" x2="129.84" y2="33.2" width="0.1524" layer="91"/><label x="130.06" y="33.8" size="1.27" layer="95"/></segment><segment><pinref part="R9" gate="G$1" pin="2"/><wire x1="77.46" y1="37.58" x2="69.84" y2="37.58" width="0.1524" layer="91"/><label x="70.06" y="38.18" size="1.27" layer="95"/></segment><segment><pinref part="C8" gate="G$1" pin="2"/><wire x1="17.46" y1="32.5" x2="9.84" y2="32.5" width="0.1524" layer="91"/><label x="10.06" y="33.1" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D0"/><wire x1="17.46" y1="141.46" x2="9.84" y2="141.46" width="0.1524" layer="91"/><label x="10.06" y="142.06" size="1.27" layer="95"/></segment></net>
<net name="RTX" class="0"><segment><pinref part="J3" gate="G$1" pin="TX"/><wire x1="77.46" y1="141.46" x2="69.84" y2="141.46" width="0.1524" layer="91"/><label x="70.06" y="142.06" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D7"/><wire x1="17.46" y1="108.44" x2="9.84" y2="108.44" width="0.1524" layer="91"/><label x="10.06" y="109.04" size="1.27" layer="95"/></segment></net>
<net name="RRX" class="0"><segment><pinref part="J3" gate="G$1" pin="RX"/><wire x1="77.46" y1="138.92" x2="69.84" y2="138.92" width="0.1524" layer="91"/><label x="70.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D6"/><wire x1="17.46" y1="126.22" x2="9.84" y2="126.22" width="0.1524" layer="91"/><label x="10.06" y="126.82" size="1.27" layer="95"/></segment></net>
<net name="ROUT" class="0"><segment><pinref part="J3" gate="G$1" pin="OUT"/><wire x1="77.46" y1="136.38" x2="69.84" y2="136.38" width="0.1524" layer="91"/><label x="70.06" y="136.98" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="D5"/><wire x1="17.46" y1="128.76" x2="9.84" y2="128.76" width="0.1524" layer="91"/><label x="10.06" y="129.36" size="1.27" layer="95"/></segment></net>
<net name="3V3" class="0"><segment><pinref part="U1" gate="G$1" pin="3V3"/><wire x1="17.46" y1="118.6" x2="9.84" y2="118.6" width="0.1524" layer="91"/><label x="10.06" y="119.2" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="1"/><wire x1="137.46" y1="141.46" x2="129.84" y2="141.46" width="0.1524" layer="91"/><label x="130.06" y="142.06" size="1.27" layer="95"/></segment></net>
<net name="E_D1" class="0"><segment><pinref part="U1" gate="G$1" pin="D1"/><wire x1="17.46" y1="138.92" x2="9.84" y2="138.92" width="0.1524" layer="91"/><label x="10.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="3"/><wire x1="137.46" y1="136.38" x2="129.84" y2="136.38" width="0.1524" layer="91"/><label x="130.06" y="136.98" size="1.27" layer="95"/></segment></net>
<net name="E_D2" class="0"><segment><pinref part="U1" gate="G$1" pin="D2"/><wire x1="17.46" y1="136.38" x2="9.84" y2="136.38" width="0.1524" layer="91"/><label x="10.06" y="136.98" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="4"/><wire x1="137.46" y1="133.84" x2="129.84" y2="133.84" width="0.1524" layer="91"/><label x="130.06" y="134.44" size="1.27" layer="95"/></segment></net>
<net name="E_D3" class="0"><segment><pinref part="U1" gate="G$1" pin="D3"/><wire x1="17.46" y1="133.84" x2="9.84" y2="133.84" width="0.1524" layer="91"/><label x="10.06" y="134.44" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="5"/><wire x1="137.46" y1="131.3" x2="129.84" y2="131.3" width="0.1524" layer="91"/><label x="130.06" y="131.9" size="1.27" layer="95"/></segment></net>
<net name="E_D4" class="0"><segment><pinref part="U1" gate="G$1" pin="D4"/><wire x1="17.46" y1="131.3" x2="9.84" y2="131.3" width="0.1524" layer="91"/><label x="10.06" y="131.9" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="6"/><wire x1="137.46" y1="128.76" x2="129.84" y2="128.76" width="0.1524" layer="91"/><label x="130.06" y="129.36" size="1.27" layer="95"/></segment></net>
<net name="GND" class="0"><segment><pinref part="BT1" gate="G$1" pin="1"/><wire x1="197.46" y1="141.46" x2="189.84" y2="141.46" width="0.1524" layer="91"/><label x="190.06" y="142.06" size="1.27" layer="95"/></segment><segment><pinref part="U1" gate="G$1" pin="GND"/><wire x1="17.46" y1="121.14" x2="9.84" y2="121.14" width="0.1524" layer="91"/><label x="10.06" y="121.74" size="1.27" layer="95"/></segment><segment><pinref part="J3" gate="G$1" pin="GND"/><wire x1="77.46" y1="133.84" x2="69.84" y2="133.84" width="0.1524" layer="91"/><label x="70.06" y="134.44" size="1.27" layer="95"/></segment><segment><pinref part="J7" gate="G$1" pin="2"/><wire x1="137.46" y1="138.92" x2="129.84" y2="138.92" width="0.1524" layer="91"/><label x="130.06" y="139.52" size="1.27" layer="95"/></segment><segment><pinref part="J4" gate="G$1" pin="A1B12"/><wire x1="197.46" y1="111.68" x2="189.84" y2="111.68" width="0.1524" layer="91"/><label x="190.06" y="112.28" size="1.27" layer="95"/></segment><segment><pinref part="J4" gate="G$1" pin="B1A12"/><wire x1="197.46" y1="83.74" x2="189.84" y2="83.74" width="0.1524" layer="91"/><label x="190.06" y="84.34" size="1.27" layer="95"/></segment><segment><pinref part="J4" gate="G$1" pin="13a"/><wire x1="197.46" y1="121.84" x2="189.84" y2="121.84" width="0.1524" layer="91"/><label x="190.06" y="122.44" size="1.27" layer="95"/></segment><segment><pinref part="J4" gate="G$1" pin="13b"/><wire x1="197.46" y1="116.76" x2="189.84" y2="116.76" width="0.1524" layer="91"/><label x="190.06" y="117.36" size="1.27" layer="95"/></segment><segment><pinref part="J4" gate="G$1" pin="14a"/><wire x1="197.46" y1="119.3" x2="189.84" y2="119.3" width="0.1524" layer="91"/><label x="190.06" y="119.9" size="1.27" layer="95"/></segment><segment><pinref part="J4" gate="G$1" pin="14b"/><wire x1="197.46" y1="114.22" x2="189.84" y2="114.22" width="0.1524" layer="91"/><label x="190.06" y="114.82" size="1.27" layer="95"/></segment><segment><pinref part="R11" gate="G$1" pin="2"/><wire x1="77.46" y1="114.22" x2="69.84" y2="114.22" width="0.1524" layer="91"/><label x="70.06" y="114.82" size="1.27" layer="95"/></segment><segment><pinref part="R12" gate="G$1" pin="2"/><wire x1="137.46" y1="111.68" x2="129.84" y2="111.68" width="0.1524" layer="91"/><label x="130.06" y="112.28" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="1"/><wire x1="77.46" y1="94.6" x2="69.84" y2="94.6" width="0.1524" layer="91"/><label x="70.06" y="95.2" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="3"/><wire x1="77.46" y1="89.52" x2="69.84" y2="89.52" width="0.1524" layer="91"/><label x="70.06" y="90.12" size="1.27" layer="95"/></segment><segment><pinref part="U2" gate="G$1" pin="9"/><wire x1="77.46" y1="74.28" x2="69.84" y2="74.28" width="0.1524" layer="91"/><label x="70.06" y="74.88" size="1.27" layer="95"/></segment><segment><pinref part="C2" gate="G$1" pin="2"/><wire x1="137.46" y1="92.06" x2="129.84" y2="92.06" width="0.1524" layer="91"/><label x="130.06" y="92.66" size="1.27" layer="95"/></segment><segment><pinref part="C7" gate="G$1" pin="2"/><wire x1="17.46" y1="91.36" x2="9.84" y2="91.36" width="0.1524" layer="91"/><label x="10.06" y="91.96" size="1.27" layer="95"/></segment><segment><pinref part="R5" gate="G$1" pin="2"/><wire x1="137.46" y1="72.44" x2="129.84" y2="72.44" width="0.1524" layer="91"/><label x="130.06" y="73.04" size="1.27" layer="95"/></segment><segment><pinref part="D1" gate="G$1" pin="2"/><wire x1="17.46" y1="52.12" x2="9.84" y2="52.12" width="0.1524" layer="91"/><label x="10.06" y="52.72" size="1.27" layer="95"/></segment><segment><pinref part="R9" gate="G$1" pin="1"/><wire x1="77.46" y1="35.04" x2="69.84" y2="35.04" width="0.1524" layer="91"/><label x="70.06" y="35.64" size="1.27" layer="95"/></segment><segment><pinref part="C8" gate="G$1" pin="1"/><wire x1="17.46" y1="29.96" x2="9.84" y2="29.96" width="0.1524" layer="91"/><label x="10.06" y="30.56" size="1.27" layer="95"/></segment><segment><pinref part="C1" gate="G$1" pin="2"/><wire x1="197.46" y1="27.42" x2="189.84" y2="27.42" width="0.1524" layer="91"/><label x="190.06" y="28.02" size="1.27" layer="95"/></segment><segment><pinref part="U3" gate="G$1" pin="2"/><wire x1="17.46" y1="10.34" x2="9.84" y2="10.34" width="0.1524" layer="91"/><label x="10.06" y="10.94" size="1.27" layer="95"/></segment><segment><pinref part="C4" gate="G$1" pin="1"/><wire x1="197.46" y1="5.26" x2="189.84" y2="5.26" width="0.1524" layer="91"/><label x="190.06" y="5.86" size="1.27" layer="95"/></segment><segment><pinref part="C5" gate="G$1" pin="1"/><wire x1="77.46" y1="-4.2" x2="69.84" y2="-4.2" width="0.1524" layer="91"/><label x="70.06" y="-3.6" size="1.27" layer="95"/></segment><segment><pinref part="R7" gate="G$1" pin="1"/><wire x1="197.46" y1="-14.36" x2="189.84" y2="-14.36" width="0.1524" layer="91"/><label x="190.06" y="-13.76" size="1.27" layer="95"/></segment><segment><pinref part="SW1" gate="G$1" pin="1"/><wire x1="137.46" y1="-40.9" x2="129.84" y2="-40.9" width="0.1524" layer="91"/><label x="130.06" y="-40.3" size="1.27" layer="95"/></segment><segment><pinref part="Q2" gate="G$1" pin="1"/><wire x1="77.46" y1="-45.98" x2="69.84" y2="-45.98" width="0.1524" layer="91"/><label x="70.06" y="-45.38" size="1.27" layer="95"/></segment></net>
</nets>
</sheet></sheets>
</schematic>
</drawing>
</eagle>
